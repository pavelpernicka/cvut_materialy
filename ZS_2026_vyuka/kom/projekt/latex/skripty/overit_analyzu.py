#!/usr/bin/env python3
"""Ověří fakta protokolu přímo v PCAPNG; vyžaduje Python 3 a OpenSSL."""
from pathlib import Path
import base64
import hashlib
import ipaddress
import json
import re
import struct
import subprocess

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT.parent / "Wednesday_0800.pcap"
raw = SOURCE.read_bytes()
assert hashlib.sha256(raw).hexdigest() == "62a87a6301606cda21c0bf9162948b07629a37fae5dfafc0ca8aaf051a4279c3"

# Dodaný soubor má little-endian PCAPNG bloky Enhanced Packet Block.
assert raw[:4] == bytes.fromhex("0a0d0d0a")
assert raw[8:12] == bytes.fromhex("4d3c2b1a")
packets = []
offset = 0
while offset < len(raw):
    kind, size = struct.unpack_from("<II", raw, offset)
    assert size >= 12 and size % 4 == 0
    assert struct.unpack_from("<I", raw, offset + size - 4)[0] == size
    if kind == 6:
        captured = struct.unpack_from("<I", raw, offset + 20)[0]
        packets.append(raw[offset + 28:offset + 28 + captured])
    offset += size
assert len(packets) == 41

def ipv4(n):
    packet = packets[n - 1]
    assert packet[12:14] == b"\x08\x00"
    return packet[14:]

def tcp(n):
    ip = ipv4(n)
    assert ip[9] == 6
    segment = ip[(ip[0] & 15) * 4:struct.unpack_from("!H", ip, 2)[0]]
    return segment, segment[(segment[12] >> 4) * 4:]

def name(data, pos):
    labels = []
    end = None
    seen = set()
    while data[pos]:
        assert pos not in seen
        seen.add(pos)
        size = data[pos]
        if size & 0xc0 == 0xc0:
            end = end if end is not None else pos + 2
            pos = ((size & 63) << 8) | data[pos + 1]
        else:
            labels.append(data[pos + 1:pos + size + 1].decode("ascii"))
            pos += size + 1
    return ".".join(labels), end if end is not None else pos + 1

def dns(n):
    _, payload = tcp(n)
    size = struct.unpack_from("!H", payload)[0]
    data = payload[2:]
    assert len(data) == size
    tid, flags, qd, an, ns, ar = struct.unpack_from("!6H", data)
    assert qd == 1 and ns == ar == 0
    query, pos = name(data, 12)
    assert struct.unpack_from("!HH", data, pos) == (16, 1)
    pos += 4
    records = []
    for _ in range(an):
        owner, pos = name(data, pos)
        rtype, cls, ttl, length = struct.unpack_from("!HHIH", data, pos)
        assert rtype == 16 and cls == 1
        pos += 10
        end = pos + length
        chunks = []
        while pos < end:
            length = data[pos]
            chunks.append(data[pos + 1:pos + 1 + length].decode("ascii"))
            pos += length + 1
        assert pos == end
        records.append({"name": owner, "ttl": ttl, "text": "".join(chunks)})
    assert pos == len(data)
    return {"frame": n, "id": hex(tid), "flags": hex(flags), "name": query,
            "dns_bytes": size, "records": records}

dns_results = []
for first, last, q, a, port, expected_name, tid, count in [
    (5, 15, 8, 10, 40015, "python.org", "0xf907", 13),
    (16, 26, 19, 21, 42573, "_dmarc.python.org", "0x274e", 1),
    (27, 37, 30, 32, 44723, "google._domainkey.python.org", "0xa16", 1),
]:
    for n in range(first, last + 1):
        seg, _ = tcp(n)
        assert set(struct.unpack_from("!HH", seg)) == {port, 53}
    assert tcp(first)[0][13] == 2 and tcp(first + 1)[0][13] == 0x12
    assert tcp(last - 3)[0][13] & 1 and tcp(last - 1)[0][13] & 1
    query, reply = dns(q), dns(a)
    assert query["id"] == reply["id"] == tid
    assert query["name"] == reply["name"] == expected_name
    assert query["flags"] == "0x100" and reply["flags"] == "0x8180"
    assert len(reply["records"]) == count
    dns_results.append(reply)
assert [r["dns_bytes"] for r in dns_results] == [983, 140, 293]
assert [[r["ttl"] for r in x["records"]] for x in dns_results] == [[300]*13, [3600], [300]]

icmp_data = []
for n, length in [(1, 1500), (3, 1280), (4, 1280)]:
    ip = ipv4(n)
    assert struct.unpack_from("!H", ip, 2)[0] == length
    assert ip[9] == 1
    icmp_data.append(ip[28:])
assert icmp_data[1] == icmp_data[2]
assert all(d.rstrip(b" ") == icmp_data[0].rstrip(b" ") for d in icmp_data)
assert struct.unpack_from("!H", ipv4(1), 6)[0] & 0x4000
error = ipv4(2)[20:]
assert error[:2] == b"\x03\x04" and struct.unpack_from("!H", error, 6)[0] == 1280
assert error[8:36] == ipv4(1)[:28]
key = bytes.fromhex(icmp_data[0].decode().strip().split(": ")[1])

def options(data):
    result = {}
    pos = 0
    while pos < len(data):
        code, size = struct.unpack_from("!HH", data, pos)
        result[code] = data[pos + 4:pos + 4 + size]
        pos += size + 4
    assert pos == len(data)
    return result

dhcp = []
for n, msgtype in [(38, 1), (39, 2), (40, 3), (41, 7)]:
    ip = packets[n - 1][14:]
    assert ip[0] >> 4 == 6 and ip[6] == 17
    udp = ip[40:]
    sport, dport = struct.unpack_from("!HH", udp)
    assert (sport, dport) == ((546, 547) if n in (38, 40) else (547, 546))
    msg = udp[8:]
    assert msg[0] == msgtype and msg[1:4].hex() == "5ce48c"
    opts = options(msg[4:])
    assert opts[1].hex() == "0001000127000004000c295af1a0"
    assert opts[3][:4].hex() == "0a000004"
    if n in (39, 40, 41):
        assert struct.unpack_from("!II", opts[3], 4) == (1800, 2880)
        address = options(opts[3][12:])[5]
        assert str(ipaddress.IPv6Address(address[:16])) == "2001:db8:cafe::14"
        assert struct.unpack_from("!II", address, 16) == (3600, 7200)
    if n in (39, 41):
        assert str(ipaddress.IPv6Address(opts[23])) == "2001:db8:cafe::53"
        assert 24 not in opts
    dhcp.append(opts)
assert dhcp[0][65001] == dhcp[3][65001] and len(dhcp[0][65001]) == 113
hidden = dhcp[0][65001].decode("ascii")
cipher_hex, iv_hex = re.findall(r"\b[0-9a-f]{32}\b", hidden)
cipher = bytes.fromhex(cipher_hex)
iv = bytes.fromhex(iv_hex)
assert len(key) == len(iv) == len(cipher) == 16
plain = subprocess.run(["openssl", "enc", "-d", "-aes-128-cbc", "-K", key.hex(),
                        "-iv", iv.hex()], input=cipher, check=True, capture_output=True).stdout
assert plain == b"Liverpool"
reencoded = subprocess.run(["openssl", "enc", "-aes-128-cbc", "-K", key.hex(),
                            "-iv", iv.hex()], input=plain, check=True, capture_output=True).stdout
assert reencoded == cipher
dkim = dns_results[2]["records"][0]["text"]
key_info = subprocess.run(["openssl", "pkey", "-pubin", "-inform", "DER", "-text", "-noout"],
                         input=base64.b64decode(dkim.split("p=")[1]), check=True,
                         capture_output=True).stdout.decode()
assert "(1024 bit)" in key_info and "65537" in key_info
result = {"source": SOURCE.name, "sha256": hashlib.sha256(raw).hexdigest(), "packets": len(packets),
          "dns": dns_results, "hidden_option": hidden, "aes_key_hex": key.hex(),
          "iv_hex": iv.hex(), "plaintext": plain.decode(), "dkim_key_bits": 1024,
          "dkim_exponent": 65537, "checks": "OK"}
(ROOT / "podklady" / "overeni.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
print("OK: 41 paketů; ICMP a MTU; 3 úplná TCP/DNS spojení; DHCPv6; RSA 1024; AES-CBC Liverpool + zpětné zašifrování.")
