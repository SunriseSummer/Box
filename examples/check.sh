#!/usr/bin/env bash
set -euo pipefail
if (( $# > 0 )) && [[ "$1" != --play || $# -gt 2 || ( $# -eq 2 && "${2:-}" != --cat-first ) ]]; then
    echo 'Usage: bash check.sh [--play [--cat-first]]' >&2
    exit 2
fi
if [[ -n "${STDX_SRC:-}" ]]; then STDX_SRC="$(cd "$STDX_SRC" && pwd)"; fi
cd "$(dirname "$0")"
command -v cjc >/dev/null || { echo 'First source the Cangjie 1.2.1 SDK envsetup.sh.' >&2; exit 1; }
cjc -v
root="$(mktemp -d)"
trap 'rm -rf -- "$root"' EXIT
mkdir -p "$root/stdlib" "$root/lib"
base="$PWD"
version="5dbb8184d13ce512e8751bd895857508a32899a5"
for module in common effect immediate; do
    file="$module.cj"
    if [[ -n "${STDX_SRC:-}" ]]; then
        cp "$STDX_SRC/$file" "$root/stdlib/$file"
    else
        curl --fail --silent --show-error --location --retry 2 --max-time 50 \
            "https://raw.githubusercontent.com/cangjielanguage/cangjie_stdx/$version/src/stdx/effect/$file" \
            --output "$root/stdlib/$file" || \
        curl --fail --silent --show-error --location --retry 2 --max-time 50 \
            "https://raw.gitcode.com/Cangjie/cangjie_stdx/raw/v1.2.1/src/stdx/effect/$file" \
            --output "$root/stdlib/$file"
    fi
done
(
    cd "$root/stdlib"
    sha256sum --check - <<'HASHES'
a32dd7ffd7112207382c071156cf37113d7e217a218fbc60626d01b11ec139c8  common.cj
1f1056aacda100b8539ff2009076b7ab9ac9f40369648ac81d1229bb11cccd7e  effect.cj
49a6fb16fff896f053c25f823c1b8c46e7c4d1164ec3915e8adf914e7d569eb0  immediate.cj
HASHES
)
cd "$root"
cjc --experimental --enable-eh -p "$root/stdlib" --output-type=staticlib \
    -o "$root/lib/libstdx.effect.a"
cjc --experimental --enable-eh --import-path "$root/lib" -L "$root/lib" \
    -lstdx.effect "$base/EffectHandlerNative.cj" -o "$root/native"
if (( $# > 0 )); then
    "$root/native" "$@"
    exit 0
fi
cjc "$base/EffectHandlerLab.cj" -o "$root/lab"
for app in native lab; do
    echo "== $app =="
    "$root/$app" | tee "$root/$app.actual"
    diff -u "$base/$app.expected" "$root/$app.actual"
done

# Compare every finished album for both input orders across implementations.
sed -n '/^All finished albums:$/,/^Plans keeping all photos/p' \
    "$root/native.actual" | sed '$d' > "$root/albums"
sed '$d' "$root/lab.actual" > "$root/portable"
diff -u "$root/portable" "$root/albums"
echo 'All album outcomes match in both orders.'

function expect_session() {
    local input="$1" expected="$2"
    shift 2
    printf '%s' "$input" | timeout 10s "$root/native" --play "$@" > "$root/session"
    if [[ "$(tail -n 1 "$root/session")" != "$expected" ]]; then
        cat "$root/session" >&2
        echo "Expected: $expected" >&2
        exit 1
    fi
}
expect_session $'save\nback\nskip\naccept\n' 'Accepted: Mountain, Cat, -'
expect_session $'skip\nback\nsave\nsave\naccept\n' 'Accepted: Mountain, Sea, Cat'
expect_session $'save\naccept\n' 'Accepted: Mountain, Cat, Sea' --cat-first
expect_session $'save\ncancel\n' 'Cancelled. Original: Mountain, -, -'
expect_session '' 'Cancelled. Original: Mountain, -, -'
expect_session $'save\nsave\n' 'Cancelled. Original: Mountain, -, -'
echo 'Interactive checks passed.'
