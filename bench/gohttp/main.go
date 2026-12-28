// Reference for the GET / benchmark. Go's HTTP stack supports a larger protocol.
package main

import (
	"fmt"
	"io"
	"log"
	"net"
	"net/http"
	"os"
	"strings"
	"time"
)

func route(w http.ResponseWriter, r *http.Request) {
	h := w.Header()
	h["Date"] = nil // Keep benchmark responses byte-stable.
	h.Set("Content-Type", "text/plain")
	h.Set("Connection", "keep-alive")
	switch r.URL.Path {
	case "/":
		io.WriteString(w, "Hello, Enoch!\n")
	case "/health":
		h.Set("Content-Type", "application/json")
		io.WriteString(w, "{\"ok\":true}\n")
	default:
		if strings.HasPrefix(r.URL.Path, "/echo/") {
			io.WriteString(w, r.URL.Path[6:])
			return
		}
		w.WriteHeader(404)
		io.WriteString(w, "not found\n")
	}
}
func main() {
	listener, err := net.Listen("tcp4", "127.0.0.1:0")
	if err != nil {
		log.Fatal(err)
	}
	fmt.Fprintln(os.Stderr, "go listening on", listener.Addr())
	s := http.Server{Handler: http.HandlerFunc(route), IdleTimeout: 15 * time.Second, ReadHeaderTimeout: 15 * time.Second, MaxHeaderBytes: 8192}
	log.Fatal(s.Serve(listener))
}
