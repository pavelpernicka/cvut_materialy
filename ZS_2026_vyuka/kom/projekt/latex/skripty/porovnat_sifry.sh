#!/usr/bin/env bash
set -euo pipefail
key=53746576656e20476572726172642020
iv=496e697420566563746f72206e6f2034
cipher=f1af7928bb6c9ecfc26082a09d461f91
printf '%s' "$cipher" | xxd -r -p > sifra.bin
opts=(-d -K "$key" -nopad -provider default -provider legacy)

openssl enc "${opts[@]}" -aes-128-cbc -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aes-128-ecb < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aes-128-cfb -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aes-128-ofb -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aes-128-ctr -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aes-128-cfb8 -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -camellia-128-cbc -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -aria-128-cbc -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -sm4-cbc -iv "$iv" < sifra.bin | xxd -g 1
openssl enc "${opts[@]}" -seed-cbc -iv "$iv" < sifra.bin | xxd -g 1

# Vysledny text bez vyplne:
openssl enc -d -aes-128-cbc -K "$key" -iv "$iv" < sifra.bin
