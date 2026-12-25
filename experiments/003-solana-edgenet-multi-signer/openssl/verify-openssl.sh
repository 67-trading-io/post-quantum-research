#!/bin/sh
# Copyright (c) 2026 Kong Solutions EDPK
# SPDX-License-Identifier: Apache-2.0
#
# Independent check of both ML-DSA-44 signatures in 67-PQ-EXP-003 with the OpenSSL
# command line only (OpenSSL 3.5 or later). Reads evidence/ and writes nothing there.
# Usage: sh openssl/verify-openssl.sh [path-to-openssl]
set -eu
OPENSSL=${1:-openssl}
HERE=$(cd "$(dirname "$0")/.." && pwd)
EV="$HERE/evidence"
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT

hex() { od -An -v -tx1 "$1" | tr -d ' \n'; }
cut_bytes() { dd if="$1" of="$2" bs=1 skip="$3" count="$4" 2>/dev/null; }

"$OPENSSL" version
MSG="$EV/message.bin"
# The message is 196 bytes. Addresses[0] (fee payer) is at bytes 42-73 and
# Addresses[1] (transfer authority) at bytes 74-105; each is that signer's context.
cut_bytes "$MSG" "$TMP/ctx-fee-payer" 42 32
cut_bytes "$MSG" "$TMP/ctx-authority" 74 32
CTX_FP=$(hex "$TMP/ctx-fee-payer")
CTX_TA=$(hex "$TMP/ctx-authority")
echo "context fee payer          $CTX_FP"
echo "context transfer authority $CTX_TA"

# SubjectPublicKeyInfo for ML-DSA-44 (OID 2.16.840.1.101.3.4.3.17): fixed 22-byte prefix + 1312-byte key.
printf '\060\202\005\062\060\013\006\011\140\206\110\001\145\003\004\003\021\003\202\005\041\000' > "$TMP/prefix"
for who in standard threshold; do
  cat "$TMP/prefix" "$EV/$who-public-key.bin" > "$TMP/$who.der"
done

fail=0
check() { # label expect der sig ctx-hex(or empty)
  label=$1; expect=$2; der=$3; sig=$4; ctx=$5
  if [ -n "$ctx" ]; then
    set -- -pkeyopt "hexcontext-string:$ctx"
  else
    set --
  fi
  if "$OPENSSL" pkeyutl -verify -rawin -pubin -keyform DER -inkey "$der" -in "$MSG" -sigfile "$sig" "$@" >/dev/null 2>&1; then got=accept; else got=reject; fi
  if [ "$got" = "$expect" ]; then echo "PASS $label: $got"; else echo "FAIL $label: $got, expected $expect"; fail=1; fi
}
check "fee payer signature, own address as context"       accept "$TMP/standard.der"  "$EV/standard-signature.bin"  "$CTX_FP"
check "transfer authority signature, own address"         accept "$TMP/threshold.der" "$EV/threshold-signature.bin" "$CTX_TA"
check "fee payer signature, other signer's address"       reject "$TMP/standard.der"  "$EV/standard-signature.bin"  "$CTX_TA"
check "transfer authority signature, other signer's address" reject "$TMP/threshold.der" "$EV/threshold-signature.bin" "$CTX_FP"
check "fee payer signature, empty context"                reject "$TMP/standard.der"  "$EV/standard-signature.bin"  ""
check "transfer authority signature, empty context"       reject "$TMP/threshold.der" "$EV/threshold-signature.bin" ""
[ "$fail" = 0 ] && echo "PASS openssl: 6/6" || { echo "FAIL openssl"; exit 1; }
