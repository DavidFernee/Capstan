// A machine to talk to, on gVisor's TCP and IPv6, which share nothing with lib/net: it echoes what it
// is told on port 443. Packets come and go on standard input and output, each after two bytes of length.
// Used by tests/net/against.py, by hand.
package main

import (
	"bufio"
	"context"
	"encoding/binary"
	"io"
	"os"

	"gvisor.dev/gvisor/pkg/buffer"
	"gvisor.dev/gvisor/pkg/tcpip"
	"gvisor.dev/gvisor/pkg/tcpip/adapters/gonet"
	"gvisor.dev/gvisor/pkg/tcpip/header"
	"gvisor.dev/gvisor/pkg/tcpip/link/channel"
	"gvisor.dev/gvisor/pkg/tcpip/network/ipv6"
	"gvisor.dev/gvisor/pkg/tcpip/stack"
	"gvisor.dev/gvisor/pkg/tcpip/transport/tcp"
)

func main() {
	s := stack.New(stack.Options{
		NetworkProtocols:   []stack.NetworkProtocolFactory{ipv6.NewProtocol},
		TransportProtocols: []stack.TransportProtocolFactory{tcp.NewProtocol},
	})
	link := channel.New(4096, 1280, "")
	if err := s.CreateNIC(1, link); err != nil {
		panic(err)
	}
	own := tcpip.AddrFrom16([16]byte{0x26, 0x06, 15: 2})
	s.AddProtocolAddress(1, tcpip.ProtocolAddress{Protocol: ipv6.ProtocolNumber,
		AddressWithPrefix: own.WithPrefix()}, stack.AddressProperties{})
	s.SetRouteTable([]tcpip.Route{{Destination: header.IPv6EmptySubnet, NIC: 1}})
	l, err := gonet.ListenTCP(s, tcpip.FullAddress{NIC: 1, Port: 443}, ipv6.ProtocolNumber)
	if err != nil {
		panic(err)
	}
	go func() {
		for {
			c, err := l.Accept()
			if err != nil {
				return
			}
			go func() { io.Copy(c, c); c.Close() }()
		}
	}()
	go func() {
		for {
			p := link.ReadContext(context.Background())
			if p == nil {
				return
			}
			v := p.ToView()
			b := v.AsSlice()
			os.Stdout.Write(append(binary.BigEndian.AppendUint16(nil, uint16(len(b))), b...))
			p.DecRef()
		}
	}()
	in := bufio.NewReader(os.Stdin)
	for {
		var n [2]byte
		if _, err := io.ReadFull(in, n[:]); err != nil {
			return
		}
		b := make([]byte, binary.BigEndian.Uint16(n[:]))
		if _, err := io.ReadFull(in, b); err != nil {
			return
		}
		p := stack.NewPacketBuffer(stack.PacketBufferOptions{Payload: buffer.MakeWithData(b)})
		link.InjectInbound(ipv6.ProtocolNumber, p)
		p.DecRef()
	}
}
