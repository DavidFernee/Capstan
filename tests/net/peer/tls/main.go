// A server on Go's TLS, which shares nothing with lib/net: it echoes what it is told. Used by
// tests/net/tls.py, by hand, for the key exchange with ML-KEM-1024.
//
//	main CERTS KEY GROUP    prints its port
package main

import (
	"crypto/tls"
	"fmt"
	"io"
	"os"
	"strconv"
)

func main() {
	c, err := tls.LoadX509KeyPair(os.Args[1], os.Args[2])
	if err != nil {
		panic(err)
	}
	group, _ := strconv.Atoi(os.Args[3])
	l, err := tls.Listen("tcp", "127.0.0.1:0", &tls.Config{Certificates: []tls.Certificate{c}, MinVersion: tls.VersionTLS13,
		NextProtos: []string{"http/1.1"}, CurvePreferences: []tls.CurveID{tls.CurveID(group)}})
	if err != nil {
		panic(err)
	}
	fmt.Println(l.Addr().String())
	for {
		s, err := l.Accept()
		if err != nil {
			return
		}
		go func() { io.Copy(s, s); s.Close() }()
	}
}
