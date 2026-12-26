package main

import (
	"bufio"
	"fmt"
	"net/netip"
	"strings"
	"testing"

	"golang.zx2c4.com/wireguard/tun/netstack"
)

func TestEarlyMediaLifecycle(t *testing.T) {
	tun, stack, err := netstack.CreateNetTUN([]netip.Addr{assigned, gateway}, nil, 1280)
	if err != nil {
		t.Fatal(err)
	}
	defer tun.Close()
	m := media{calls: make(map[string]*call), stack: stack, ip: assigned}
	defer m.reap(1 << 62)
	send := func(side int, id, method string, seq, status, port int) {
		t.Helper()
		line := method + " sip:x SIP/2.0"
		if status != 0 {
			line = fmt.Sprintf("SIP/2.0 %d Test", status)
		}
		body := ""
		if port != 0 {
			body = sdp([]string{"127.0.0.1", "10.203.0.1"}[side], port)
		}
		msg := fmt.Sprintf("%s\r\nCall-ID: %s\r\nCSeq: %d %s\r\nContent-Type: application/sdp\r\nContent-Length: %d\r\n\r\n%s", line, id, seq, method, len(body), body)
		if _, err := m.frame(bufio.NewReader(strings.NewReader(msg)), side); err != nil {
			t.Fatal(err)
		}
	}
	early := func(id string, from int) {
		t.Helper()
		ports := [2]int{32192, 11992}
		send(from, id, "INVITE", 1, 0, ports[from])
		send(1-from, id, "INVITE", 1, 183, ports[1-from])
		if c := m.calls[id]; c == nil || c.pairs[0].local == nil || c.pairs[1].local == nil {
			t.Fatal("missing early media")
		}
	}

	early("busy", 0)
	send(1, "busy", "INVITE", 1, 486, 0)
	if len(m.calls) != 0 {
		t.Fatal("busy after early media leaked a relay")
	}

	// The next inbound call must be able to reuse exactly the same sockets.
	early("cancel", 1)
	send(1, "cancel", "CANCEL", 1, 0, 0)
	if c := m.calls["cancel"]; c == nil || c.pairs != [2]relay{} {
		t.Fatal("CANCEL held early sockets while waiting for the final response")
	}
	send(0, "cancel", "CANCEL", 1, 200, 0)
	send(0, "cancel", "INVITE", 1, 487, 0)
	if len(m.calls) != 0 {
		t.Fatal("cancel after early media leaked a relay")
	}

	early("crossing", 0)
	send(0, "crossing", "CANCEL", 1, 0, 0)
	send(1, "crossing", "INVITE", 1, 200, 0)
	if c := m.calls["crossing"]; c == nil || c.pairs[0].local == nil || c.pairs[1].local == nil {
		t.Fatal("a crossing 2xx should restore both media ports")
	}
	send(0, "crossing", "BYE", 2, 0, 0)

	early("answered", 0)
	send(1, "answered", "INVITE", 1, 200, 0)
	original := m.calls["answered"].pairs
	send(0, "answered", "INVITE", 2, 0, 32194)
	send(1, "answered", "INVITE", 2, 488, 0)
	if c := m.calls["answered"]; c == nil || c.pairs != original || c.ports[0] != 32192 {
		t.Fatal("rejected re-INVITE disrupted an established call")
	}
	send(0, "answered", "INVITE", 3, 0, 32194)
	send(1, "answered", "INVITE", 3, 200, 11994)
	if c := m.calls["answered"]; c == nil || c.pairs[0].local == nil || c.ports != [2]uint16{32194, 11994} {
		t.Fatal("accepted re-INVITE did not switch media")
	}
	send(0, "answered", "BYE", 4, 0, 0)
	if len(m.calls) != 0 {
		t.Fatal("BYE leaked a relay")
	}
}
