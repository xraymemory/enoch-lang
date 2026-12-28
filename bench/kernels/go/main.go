package main

import (
	"fmt"
	"os"
	"strconv"
)

func mix(n, seed int64) int64 {
	x := seed
	for i := int64(0); i < n; i++ {
		x = (x*1664525 + 1013904223) & 2147483647
		x = x ^ (x >> 11)
	}
	return x
}
func main() {
	n := int64(60000000)
	if len(os.Args) > 1 {
		if v, e := strconv.ParseInt(os.Args[1], 10, 64); e == nil {
			n = v
		}
	}
	fmt.Println(mix(n, 12345))
}
