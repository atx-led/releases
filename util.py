import hashlib
import subprocess as sp
import urllib.parse

# Check out my new mixtape, it's called: Roll Your Own Crypto, Vol. 1

# Basically, I just want a simple encryption/decryption function that doesn't
# rely on external code. From what I know about cryptography, this should be
# quite strong. It will certainly be a lot easier to get our code in some
# other way than cracking this (such as intercepting syscalls to unmount
# our ramdisk, and deobfuscating the code from there)

def keystream(key):
    while True:
        hasher = hashlib.sha3_512(key)
        key = hasher.digest()
        hasher.update(b'output')
        yield from hasher.digest()

def crypt(key, data):
    return bytes(k ^ d for k, d in zip(keystream(key), data))

def crypt_f(key, path_in, path_out):
    with open(path_in, 'rb') as f_in:
        with open(path_out, 'wb') as f_out:
            f_out.write(crypt(key, f_in.read()))

def dali_uart():
    # The Pi 5's /dev/serial0 normally leads to its separate debug connector.
    # UART0 is the PL011 wired to GPIO 14/15 on our Pi 5 image.
    try:
        with open("/proc/device-tree/model", "rb") as f:
            model = f.read().rstrip(b"\0\n").partition(b" Rev ")[0]
    except OSError:
        # Older systems without a device tree use the original serial port.
        return "/dev/ttyS0"
    if model in (b"Raspberry Pi 5", b"Raspberry Pi 5 Model B"):
        return "/dev/ttyAMA0"
    return "/dev/ttyS0"

def key_url(params):
    # Legacy and Trixie hubs share a release tag. Missing OS metadata must
    # never prevent the hub from requesting its key.
    try:
        with open("/etc/os-release", encoding="utf-8") as f:
            release = dict(line.strip().split("=", 1) for line in f if "=" in line)
    except (OSError, UnicodeError):
        release = {}
    if release.get("VERSION_CODENAME", "").strip("\"'") == "trixie":
        params = dict(params, os="trixie")
    return "https://key.dalihub.com/?" + urllib.parse.urlencode(params)

def run(args, shell=True, check=0, stdout=sp.PIPE, stderr=sp.PIPE, **kwargs):
    proc = sp.run(args, shell=shell, check=check, stdout=stdout,
            stderr=stderr, **kwargs)
    if proc.returncode:
        print(proc.stdout)
        print(proc.stderr)
        assert 0
    return proc
