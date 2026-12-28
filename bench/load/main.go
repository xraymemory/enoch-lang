// Command load drives a loopback server using fixed-size HTTP/1.1 pipelines.
// Each connection checks a full response, then compares every byte of each batch.
package main

import (
	"bufio"
	"bytes"
	"encoding/json"
	"flag"
	"fmt"
	"io"
	"log"
	"net"
	"os"
	"sync"
	"time"
)

const request = "GET / HTTP/1.1\r\nHost: localhost\r\n\r\n"
const body = "Hello, Enoch!\n"
const bins = 100001

type worker struct {
	sock                   net.Conn
	request, expected, got []byte
	hist                   [bins]uint32
	batches                int
}

func (w *worker) init(addr string, depth int) {
	conn, err := net.DialTimeout("tcp", addr, 5*time.Second)
	if err != nil {
		log.Fatal(err)
	}
	w.sock = conn
	if err = conn.SetDeadline(time.Now().Add(5 * time.Second)); err != nil {
		log.Fatal(err)
	}
	if _, err = io.WriteString(conn, request); err != nil {
		log.Fatal(err)
	}
	r := bufio.NewReader(conn)
	var packet []byte
	for {
		line, err := r.ReadBytes('\n')
		if err != nil {
			log.Fatal(err)
		}
		packet = append(packet, line...)
		if len(packet) > 8192 {
			log.Fatal("unexpected headers")
		}
		if bytes.Equal(line, []byte("\r\n")) {
			break
		}
	}
	if !bytes.HasPrefix(packet, []byte("HTTP/1.1 200 OK\r\n")) || !bytes.Contains(packet, []byte("\r\nContent-Length: 14\r\n")) {
		log.Fatalf("unexpected response %q", packet)
	}
	first := make([]byte, len(body))
	if _, err = io.ReadFull(r, first); err != nil || string(first) != body || r.Buffered() != 0 {
		log.Fatalf("body mismatch %q (%v)", first, err)
	}
	packet = append(packet, first...)
	w.expected = bytes.Repeat(packet, depth)
	w.request = bytes.Repeat([]byte(request), depth)
	w.got = make([]byte, len(w.expected))
}
func (w *worker) drive(stop time.Time) {
	if err := w.sock.SetDeadline(stop.Add(5 * time.Second)); err != nil {
		log.Fatal(err)
	}
	for t := time.Now(); t.Before(stop); t = time.Now() {
		if _, err := w.sock.Write(w.request); err != nil {
			log.Fatal(err)
		}
		if _, err := io.ReadFull(w.sock, w.got); err != nil {
			log.Fatal(err)
		}
		if !bytes.Equal(w.got, w.expected) {
			log.Fatal("response changed or corrupt")
		}
		elapsed := time.Since(t).Microseconds()
		if elapsed >= bins {
			elapsed = bins - 1
		}
		w.hist[elapsed]++
		w.batches++
	}
}
func main() {
	addr := flag.String("addr", "127.0.0.1:8080", "loopback target")
	duration := flag.Duration("time", 3*time.Second, "measurement window")
	depth := flag.Int("pipeline", 1, "requests per batch")
	n := flag.Int("connections", 64, "concurrent clients")
	flag.Parse()
	host, _, err := net.SplitHostPort(*addr)
	if err != nil || !net.ParseIP(host).IsLoopback() || *n < 1 || *n > 512 || *depth < 1 || *depth > 256 || *duration <= 0 {
		log.Fatal("expected a loopback IP, 1..512 connections, and pipeline 1..256")
	}
	ws := make([]worker, *n)
	start := make(chan struct{})
	var ready, complete sync.WaitGroup
	ready.Add(*n)
	complete.Add(*n)
	var deadline time.Time
	for i := range ws {
		go func(w *worker) {
			w.init(*addr, *depth)
			ready.Done()
			<-start
			w.drive(deadline)
			complete.Done()
		}(&ws[i])
	}
	ready.Wait()
	beg := time.Now()
	deadline = beg.Add(*duration)
	close(start)
	complete.Wait()
	elapsed := time.Since(beg)
	var hist [bins]int
	count := 0
	for i := range ws {
		w := &ws[i]
		w.sock.Close()
		count += w.batches
		for k, v := range w.hist {
			hist[k] += int(v)
		}
	}
	if count == 0 {
		log.Fatal("no completed batches")
	}
	percentile := func(p int) int {
		c := 0
		for k, v := range hist {
			c += v
			if 100*c >= count*p {
				return k
			}
		}
		panic("inconsistent histogram")
	}
	if err := json.NewEncoder(os.Stdout).Encode(map[string]any{
		"connections": *n, "pipeline": *depth, "validated": count * *depth, "seconds": elapsed.Seconds(),
		"requests_per_second": float64(count**depth) / elapsed.Seconds(),
		"batch_p50_us":        percentile(50), "batch_p95_us": percentile(95), "batch_p99_us": percentile(99),
	}); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
}
