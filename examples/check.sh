#!/usr/bin/env bash
set -euo pipefail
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
cjc "$base/EffectHandlerLab.cj" -o "$root/lab"
for app in native lab; do
    echo "== $app =="
    "$root/$app" | tee "$root/$app.actual"
    diff -u "$base/$app.expected" "$root/$app.actual"
done

# Replace only the retry rule, then update its expected metrics.
# The general-purpose probe, visit, drive, and risk functions are unchanged.
sed -e '/^    return perform Fetch("backup")$/c\
    let second = perform Fetch("backup")\
    if (second.isSome()) { return second }\
    return perform Fetch("mirror")' \
    -e 's/countPaths(root) == 3/countPaths(root) == 4/' \
    -e 's/0.019999/0.004999/g' -e 's/0.020001/0.005001/g' \
    "$base/EffectHandlerNative.cj" > "$root/Mirror.cj"
cjc --experimental --enable-eh --import-path "$root/lib" -L "$root/lib" \
    -lstdx.effect "$root/Mirror.cj" -o "$root/mirror"
echo '== mirror =='
"$root/mirror" | tee "$root/mirror.actual"
diff -u "$base/mirror.expected" "$root/mirror.actual"
echo 'Outputs match the reference files.'
