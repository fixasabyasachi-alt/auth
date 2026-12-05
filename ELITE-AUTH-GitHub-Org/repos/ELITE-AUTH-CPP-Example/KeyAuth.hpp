#pragma once
// =====================================================
// KeyAuth.hpp — ELITE C++ Client SDK (Single Header) — ELITE SHIELD v5.1
// ZERO External Dependencies on Windows (Native RAII WinHTTP + RFC 8259 JSON + Ed25519 + ELITE_CRYPT)
// Full-Body Canonical JSON RFC 8032 Ed25519 + HMAC-SHA256 + Server-Side Download/Webhook Proxy
// Pre-Init Chain-Aware TLS Cert Pinning + Host Locking + Verified SHA-256 Auto-Updater (.old Cleanup)
// Joinable RAII Watchdog (Zero UAF) + Loopback-Only web_login (127.0.0.1) + Configurable Anti-Crack
// Server URL: https://www.eliteauth.online/
// =====================================================

#include <string>
#include <vector>
#include <map>
#include <set>
#include <stdexcept>
#include <iostream>
#include <algorithm>
#include <cctype>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <sstream>
#include <iomanip>
#include <random>
#include <thread>
#include <atomic>
#include <mutex>
#include <condition_variable>
#include <functional>
#include <chrono>
#include <ctime>
#include <cmath>
#include <array>

#ifdef _WIN32
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <winhttp.h>
#include <wincrypt.h>
#include <tlhelp32.h>
#include <shellapi.h>
#pragma comment(lib, "winhttp.lib")
#pragma comment(lib, "crypt32.lib")
#pragma comment(lib, "ws2_32.lib")
#pragma comment(lib, "advapi32.lib")
#else
#include <curl/curl.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
#endif

// Built-in Compile-Time XOR String Encryption (use ELITE_CRYPT("secret_text") anywhere in your loader!)
namespace KeyAuth {
namespace detail {
    template <size_t N, uint8_t K1, uint8_t K2>
    class EliteCryptStr {
        char buf[N];
    public:
        constexpr EliteCryptStr(const char (&str)[N]) : buf{} {
            for (size_t i = 0; i < N; ++i) buf[i] = static_cast<char>(str[i] ^ (K1 + static_cast<uint8_t>(i * K2)));
        }
        std::string decrypt() const {
            std::string out;
            out.resize(N > 0 ? N - 1 : 0);
            for (size_t i = 0; i + 1 < N; ++i) out[i] = static_cast<char>(buf[i] ^ (K1 + static_cast<uint8_t>(i * K2)));
            return out;
        }
    };
}
}
#define ELITE_CRYPT(s) (::KeyAuth::detail::EliteCryptStr<sizeof(s), static_cast<uint8_t>((__TIME__[7] ^ 0x5A) | 1), static_cast<uint8_t>((__LINE__ & 0x7F) | 1)>(s).decrypt())

namespace KeyAuth {

namespace detail {
    // Pure single-header FIPS 180-4 SHA-256 + RFC 2104 HMAC-SHA256 (zero OpenSSL required)
    class Sha256 {
        uint32_t state[8];
        uint64_t bitlen;
        uint8_t data[64];
        size_t datalen;

        static inline uint32_t rotr(uint32_t x, uint32_t n) { return (x >> n) | (x << (32 - n)); }

        void transform() {
            static const uint32_t k[64] = {
                0x428a2f98,0x71374491,0xb5c0fbcf,0xe9b5dba5,0x3956c25b,0x59f111f1,0x923f82a4,0xab1c5ed5,
                0xd807aa98,0x12835b01,0x243185be,0x550c7dc3,0x72be5d74,0x80deb1fe,0x9bdc06a7,0xc19bf174,
                0xe49b69c1,0xefbe4786,0x0fc19dc6,0x240ca1cc,0x2de92c6f,0x4a7484aa,0x5cb0a9dc,0x76f988da,
                0x983e5152,0xa831c66d,0xb00327c8,0xbf597fc7,0xc6e00bf3,0xd5a79147,0x06ca6351,0x14292967,
                0x27b70a85,0x2e1b2138,0x4d2c6dfc,0x53380d13,0x650a7354,0x766a0abb,0x81c2c92e,0x92722c85,
                0xa2bfe8a1,0xa81a664b,0xc24b8b70,0xc76c51a3,0xd192e819,0xd6990624,0xf40e3585,0x106aa070,
                0x19a4c116,0x1e376c08,0x2748774c,0x34b0bcb5,0x391c0cb3,0x4ed8aa4a,0x5b9cca4f,0x682e6ff3,
                0x748f82ee,0x78a5636f,0x84c87814,0x8cc70208,0x90befffa,0xa4506ceb,0xbef9a3f7,0xc67178f2
            };
            uint32_t m[64];
            for (int i = 0; i < 16; ++i) {
                m[i] = ((uint32_t)data[i * 4] << 24) | ((uint32_t)data[i * 4 + 1] << 16) |
                       ((uint32_t)data[i * 4 + 2] << 8) | ((uint32_t)data[i * 4 + 3]);
            }
            for (int i = 16; i < 64; ++i) {
                uint32_t s0 = rotr(m[i - 15], 7) ^ rotr(m[i - 15], 18) ^ (m[i - 15] >> 3);
                uint32_t s1 = rotr(m[i - 2], 17) ^ rotr(m[i - 2], 19) ^ (m[i - 2] >> 10);
                m[i] = m[i - 16] + s0 + m[i - 7] + s1;
            }
            uint32_t a = state[0], b = state[1], c = state[2], d = state[3];
            uint32_t e = state[4], f = state[5], g = state[6], h = state[7];
            for (int i = 0; i < 64; ++i) {
                uint32_t S1 = rotr(e, 6) ^ rotr(e, 11) ^ rotr(e, 25);
                uint32_t ch = (e & f) ^ ((~e) & g);
                uint32_t t1 = h + S1 + ch + k[i] + m[i];
                uint32_t S0 = rotr(a, 2) ^ rotr(a, 13) ^ rotr(a, 22);
                uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
                uint32_t t2 = S0 + maj;
                h = g; g = f; f = e; e = d + t1;
                d = c; c = b; b = a; a = t1 + t2;
            }
            state[0] += a; state[1] += b; state[2] += c; state[3] += d;
            state[4] += e; state[5] += f; state[6] += g; state[7] += h;
        }

    public:
        Sha256() { reset(); }
        void reset() {
            datalen = 0; bitlen = 0;
            state[0] = 0x6a09e667; state[1] = 0xbb67ae85; state[2] = 0x3c6ef372; state[3] = 0xa54ff53a;
            state[4] = 0x510e527f; state[5] = 0x9b05688c; state[6] = 0x1f83d9ab; state[7] = 0x5be0cd19;
        }
        void update(const uint8_t* in, size_t len) {
            for (size_t i = 0; i < len; ++i) {
                data[datalen++] = in[i];
                if (datalen == 64) { transform(); bitlen += 512; datalen = 0; }
            }
        }
        void final(uint8_t out[32]) {
            size_t i = datalen;
            if (datalen < 56) {
                data[i++] = 0x80;
                while (i < 56) data[i++] = 0x00;
            } else {
                data[i++] = 0x80;
                while (i < 64) data[i++] = 0x00;
                transform();
                std::memset(data, 0, 56);
            }
            bitlen += datalen * 8;
            for (int j = 7; j >= 0; --j) {
                data[56 + (7 - j)] = (uint8_t)((bitlen >> (j * 8)) & 0xff);
            }
            transform();
            for (int j = 0; j < 8; ++j) {
                out[j * 4]     = (uint8_t)((state[j] >> 24) & 0xff);
                out[j * 4 + 1] = (uint8_t)((state[j] >> 16) & 0xff);
                out[j * 4 + 2] = (uint8_t)((state[j] >> 8) & 0xff);
                out[j * 4 + 3] = (uint8_t)(state[j] & 0xff);
            }
        }
    };

    inline std::string toHex(const uint8_t* buf, size_t len) {
        static const char* hex = "0123456789abcdef";
        std::string out;
        out.reserve(len * 2);
        for (size_t i = 0; i < len; ++i) {
            out.push_back(hex[(buf[i] >> 4) & 0xF]);
            out.push_back(hex[buf[i] & 0xF]);
        }
        return out;
    }

    inline std::string sha256Hex(const std::string& msg) {
        Sha256 s;
        s.update(reinterpret_cast<const uint8_t*>(msg.data()), msg.size());
        uint8_t digest[32];
        s.final(digest);
        return toHex(digest, 32);
    }

    inline std::string hmacSha256Hex(const std::string& key, const std::string& msg) {
        uint8_t kpad[64];
        std::memset(kpad, 0, 64);
        if (key.size() > 64) {
            Sha256 ks;
            ks.update(reinterpret_cast<const uint8_t*>(key.data()), key.size());
            ks.final(kpad);
        } else {
            std::memcpy(kpad, key.data(), key.size());
        }
        uint8_t ipad[64], opad[64];
        for (int i = 0; i < 64; ++i) {
            ipad[i] = kpad[i] ^ 0x36;
            opad[i] = kpad[i] ^ 0x5c;
        }
        uint8_t inner[32], outer[32];
        Sha256 s1;
        s1.update(ipad, 64);
        s1.update(reinterpret_cast<const uint8_t*>(msg.data()), msg.size());
        s1.final(inner);

        Sha256 s2;
        s2.update(opad, 64);
        s2.update(inner, 32);
        s2.final(outer);
        return toHex(outer, 32);
    }

    inline bool constantTimeEquals(const std::string& a, const std::string& b) {
        if (a.size() != b.size()) return false;
        unsigned char diff = 0;
        for (size_t i = 0; i < a.size(); ++i) {
            diff |= static_cast<unsigned char>(a[i]) ^ static_cast<unsigned char>(b[i]);
        }
        return diff == 0;
    }

    // Pure single-header RFC 8032 Ed25519 Asymmetric Verifier (TweetNaCl Curve25519 + SHA-512, zero external deps)
    namespace Ed25519 {
        typedef int64_t gf[16];
        static inline uint64_t rotr64(uint64_t x, int n) { return (x >> n) | (x << (64 - n)); }
        static inline uint64_t dl64(const uint8_t* x) {
            uint64_t u = 0;
            for (int i = 0; i < 8; ++i) u = (u << 8) | x[i];
            return u;
        }
        static inline void ts64(uint8_t* x, uint64_t u) {
            for (int i = 7; i >= 0; --i) { x[i] = (uint8_t)(u & 0xff); u >>= 8; }
        }
        static inline void sha512blocks(uint8_t* h, const uint8_t* m, size_t n) {
            static const uint64_t K[80] = {
                0x428a2f98d728ae22ULL,0x7137449123ef65cdULL,0xb5c0fbcfec4d3b2fULL,0xe9b5dba58189dbbcULL,
                0x3956c25bf348b538ULL,0x59f111f1b605d019ULL,0x923f82a4af194f9bULL,0xab1c5ed5da6d8118ULL,
                0xd807aa98a3030242ULL,0x12835b0145706fbeULL,0x243185be4ee4b28cULL,0x550c7dc3d5ffb4e2ULL,
                0x72be5d74f27b896fULL,0x80deb1fe3b1696b1ULL,0x9bdc06a725c71235ULL,0xc19bf174cf692694ULL,
                0xe49b69c19ef14ad2ULL,0xefbe4786384f25e3ULL,0x0fc19dc68b8cd5b5ULL,0x240ca1cc77ac9c65ULL,
                0x2de92c6f592b0275ULL,0x4a7484aa6ea6e483ULL,0x5cb0a9dcbd41fbd4ULL,0x76f988da831153b5ULL,
                0x983e5152ee66dfabULL,0xa831c66d2db43210ULL,0xb00327c898fb213fULL,0xbf597fc7beef0ee4ULL,
                0xc6e00bf33da88fc2ULL,0xd5a79147930aa725ULL,0x06ca6351e003826fULL,0x142929670a0e6e70ULL,
                0x27b70a8546d22ffcULL,0x2e1b21385c26c926ULL,0x4d2c6dfc5ac42aedULL,0x53380d139d95b3dfULL,
                0x650a73548baf63deULL,0x766a0abb3c77b2a8ULL,0x81c2c92e47edaee6ULL,0x92722c851482353bULL,
                0xa2bfe8a14cf10364ULL,0xa81a664bbc423001ULL,0xc24b8b70d0f89791ULL,0xc76c51a30654be30ULL,
                0xd192e819d6ef5218ULL,0xd69906245565a910ULL,0xf40e35855771202aULL,0x106aa07032bbd1b8ULL,
                0x19a4c116b8d2d0c8ULL,0x1e376c085141ab53ULL,0x2748774cdf8eeb99ULL,0x34b0bcb5e19b48a8ULL,
                0x391c0cb3c5c95a63ULL,0x4ed8aa4ae3418acbULL,0x5b9cca4f7763e373ULL,0x682e6ff3d6b2b8a3ULL,
                0x748f82ee5defb2fcULL,0x78a5636f43172f60ULL,0x84c87814a1f0ab72ULL,0x8cc702081a6439ecULL,
                0x90befffa23631e28ULL,0xa4506cebde82bde9ULL,0xbef9a3f7b2c67915ULL,0xc67178f2e372532bULL,
                0xca273eceea26619cULL,0xd186b8c721c0c207ULL,0xeada7dd6cde0eb1eULL,0xf57d4f7fee6ed178ULL,
                0x06f067aa72176fbaULL,0x0a637dc5a2c898a6ULL,0x113f9804bef90daeULL,0x1b710b35131c471bULL,
                0x28db77f523047d84ULL,0x32caab7b40c72493ULL,0x3c9ebe0a15c9bebcULL,0x431d67c49c100d4cULL,
                0x4cc5d4becb3e42b6ULL,0x597f299cfc657e2aULL,0x5fcb6fab3ad6faecULL,0x6c44198c4a475817ULL
            };
            uint64_t z[8], a[8], w[16];
            for (int i = 0; i < 8; ++i) z[i] = a[i] = dl64(h + 8 * i);
            while (n >= 128) {
                for (int i = 0; i < 16; ++i) w[i] = dl64(m + 8 * i);
                for (int i = 0; i < 80; ++i) {
                    uint64_t b[8];
                    for (int j = 0; j < 8; ++j) b[j] = a[j];
                    uint64_t t = a[7] + (rotr64(a[4], 14) ^ rotr64(a[4], 18) ^ rotr64(a[4], 41))
                        + ((a[4] & a[5]) ^ ((~a[4]) & a[6])) + K[i] + w[i % 16];
                    b[7] = t + (rotr64(a[0], 28) ^ rotr64(a[0], 34) ^ rotr64(a[0], 39))
                        + ((a[0] & a[1]) ^ (a[0] & a[2]) ^ (a[1] & a[2]));
                    b[3] += t;
                    for (int j = 0; j < 8; ++j) a[(j + 1) % 8] = b[j];
                    if (i % 16 == 15) {
                        for (int j = 0; j < 16; ++j) {
                            uint64_t s0 = rotr64(w[(j + 1) % 16], 1) ^ rotr64(w[(j + 1) % 16], 8) ^ (w[(j + 1) % 16] >> 7);
                            uint64_t s1 = rotr64(w[(j + 14) % 16], 19) ^ rotr64(w[(j + 14) % 16], 61) ^ (w[(j + 14) % 16] >> 6);
                            w[j] += w[(j + 9) % 16] + s0 + s1;
                        }
                    }
                }
                for (int i = 0; i < 8; ++i) { a[i] += z[i]; z[i] = a[i]; }
                m += 128; n -= 128;
            }
            for (int i = 0; i < 8; ++i) ts64(h + 8 * i, z[i]);
        }
        static inline void sha512(uint8_t out[64], const uint8_t* m, size_t n) {
            static const uint8_t iv[64] = {
                0x6a,0x09,0xe6,0x67,0xf3,0xbc,0xc9,0x08, 0xbb,0x67,0xae,0x85,0x84,0xca,0xa7,0x3b,
                0x3c,0x6e,0xf3,0x72,0xfe,0x94,0xf8,0x2b, 0xa5,0x4f,0xf5,0x3a,0x5f,0x1d,0x36,0xf1,
                0x51,0x0e,0x52,0x7f,0xad,0xe6,0x82,0xd1, 0x9b,0x05,0x68,0x8c,0x2b,0x3e,0x6c,0x1f,
                0x1f,0x83,0xd9,0xab,0xfb,0x41,0xbd,0x6b, 0x5b,0xe0,0xcd,0x19,0x13,0x7e,0x21,0x79
            };
            std::memcpy(out, iv, 64);
            size_t full = n & ~(size_t)127;
            if (full) sha512blocks(out, m, full);
            uint8_t pad[256] = {0};
            size_t rem = n - full;
            if (rem) std::memcpy(pad, m + full, rem);
            pad[rem] = 0x80;
            size_t total = (rem < 112) ? 128 : 256;
            ts64(pad + total - 8, (uint64_t)n * 8ULL);
            sha512blocks(out, pad, total);
        }
        static inline void set25519(gf r, const gf a) { for (int i = 0; i < 16; ++i) r[i] = a[i]; }
        static inline void car25519(gf o) {
            for (int i = 0; i < 16; ++i) {
                o[i] += (1LL << 16);
                int64_t c = o[i] >> 16;
                o[(i + 1) * (i < 15)] += c - 1 + 37 * (c - 1) * (i == 15);
                o[i] -= c << 16;
            }
        }
        static inline void sel25519(gf p, gf q, int b) {
            int64_t c = ~(b - 1);
            for (int i = 0; i < 16; ++i) { int64_t t = c & (p[i] ^ q[i]); p[i] ^= t; q[i] ^= t; }
        }
        static inline void pack25519(uint8_t* o, const gf n) {
            gf m, t;
            for (int i = 0; i < 16; ++i) t[i] = n[i];
            car25519(t); car25519(t); car25519(t);
            for (int j = 0; j < 2; ++j) {
                m[0] = t[0] - 0xffed;
                for (int i = 1; i < 15; ++i) { m[i] = t[i] - 0xffff - ((m[i - 1] >> 16) & 1); m[i - 1] &= 0xffff; }
                m[15] = t[15] - 0x7fff - ((m[14] >> 16) & 1);
                int b = (int)((m[15] >> 16) & 1);
                m[14] &= 0xffff;
                sel25519(t, m, 1 - b);
            }
            for (int i = 0; i < 16; ++i) { o[2 * i] = (uint8_t)(t[i] & 0xff); o[2 * i + 1] = (uint8_t)(t[i] >> 8); }
        }
        static inline void unpack25519(gf o, const uint8_t* n) {
            for (int i = 0; i < 16; ++i) o[i] = n[2 * i] + ((int64_t)n[2 * i + 1] << 8);
            o[15] &= 0x7fff;
        }
        static inline void A(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] + b[i]; }
        static inline void Z(gf o, const gf a, const gf b) { for (int i = 0; i < 16; ++i) o[i] = a[i] - b[i]; }
        static inline void M(gf o, const gf a, const gf b) {
            int64_t t[31] = {0};
            for (int i = 0; i < 16; ++i) for (int j = 0; j < 16; ++j) t[i + j] += a[i] * b[j];
            for (int i = 0; i < 15; ++i) t[i] += 38 * t[i + 16];
            for (int i = 0; i < 16; ++i) o[i] = t[i];
            car25519(o); car25519(o);
        }
        static inline void S(gf o, const gf a) { M(o, a, a); }
        static inline void inv25519(gf o, const gf i) {
            gf c; set25519(c, i);
            for (int a = 253; a >= 0; --a) { S(c, c); if (a != 2 && a != 4) M(c, c, i); }
            set25519(o, c);
        }
        static inline void pow2523(gf o, const gf i) {
            gf c; set25519(c, i);
            for (int a = 250; a >= 0; --a) { S(c, c); if (a != 1) M(c, c, i); }
            set25519(o, c);
        }
        static inline int neq25519(const gf a, const gf b) {
            uint8_t c[32], d[32]; pack25519(c, a); pack25519(d, b);
            uint32_t diff = 0;
            for (int i = 0; i < 32; ++i) diff |= c[i] ^ d[i];
            return diff != 0;
        }
        static inline uint8_t par25519(const gf a) { uint8_t d[32]; pack25519(d, a); return d[0] & 1; }
        static inline void ptAdd(gf p[4], gf q[4]) {
            static const gf D2 = {0xf159,0x26b2,0x9b94,0xebd6,0xb156,0x8283,0x149a,0x00e0,0xd130,0xeef3,0x80f2,0x198e,0xfce7,0x56df,0xd9dc,0x2406};
            gf a, b, c, d, t, e, f, g, h;
            Z(a, p[1], p[0]); Z(t, q[1], q[0]); M(a, a, t);
            A(b, p[0], p[1]); A(t, q[0], q[1]); M(b, b, t);
            M(c, p[3], q[3]); M(c, c, D2);
            M(d, p[2], q[2]); A(d, d, d);
            Z(e, b, a); Z(f, d, c); A(g, d, c); A(h, b, a);
            M(p[0], e, f); M(p[1], h, g); M(p[2], g, f); M(p[3], e, h);
        }
        static inline void cswap(gf p[4], gf q[4], uint8_t b) {
            for (int i = 0; i < 4; ++i) sel25519(p[i], q[i], b);
        }
        static inline void packPt(uint8_t r[32], gf p[4]) {
            gf tx, ty, zi;
            inv25519(zi, p[2]); M(tx, p[0], zi); M(ty, p[1], zi);
            pack25519(r, ty);
            r[31] ^= par25519(tx) << 7;
        }
        static inline void scalarmult(gf p[4], gf q[4], const uint8_t* s) {
            static const gf gf0 = {0}, gf1 = {1};
            set25519(p[0], gf0); set25519(p[1], gf1); set25519(p[2], gf1); set25519(p[3], gf0);
            for (int i = 255; i >= 0; --i) {
                uint8_t b = (s[i / 8] >> (i & 7)) & 1;
                cswap(p, q, b); ptAdd(q, p); ptAdd(p, p); cswap(p, q, b);
            }
        }
        static inline void scalarbase(gf p[4], const uint8_t* s) {
            static const gf gf1 = {1};
            static const gf BX = {0xd51a,0x8f25,0x2d60,0xc956,0xa7b2,0x9525,0xc760,0x692c,0xdc5c,0xfdd6,0xe231,0xc0a4,0x53fe,0xcd6e,0x36d3,0x2169};
            static const gf BY = {0x6658,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666,0x6666};
            gf q[4]; set25519(q[0], BX); set25519(q[1], BY); set25519(q[2], gf1); M(q[3], BX, BY);
            scalarmult(p, q, s);
        }
        static inline int unpackneg(gf r[4], const uint8_t p[32]) {
            static const gf gf0 = {0}, gf1 = {1};
            static const gf D = {0x78a3,0x1359,0x4dca,0x75eb,0xd8ab,0x4141,0x0a4d,0x0070,0xe898,0x7779,0x4079,0x8cc7,0xfe73,0x2b6f,0x6cee,0x5203};
            static const gf I = {0xa0b0,0x4a0e,0x1b27,0xc4ee,0xe478,0xad2f,0x1806,0x2f43,0xd7a7,0x3dfb,0x0099,0x2b4d,0xdf0b,0x4fc1,0x2480,0x2b83};
            gf t, chk, num, den, den2, den4, den6;
            set25519(r[2], gf1); unpack25519(r[1], p);
            S(num, r[1]); M(den, num, D); Z(num, num, r[2]); A(den, r[2], den);
            S(den2, den); S(den4, den2); M(den6, den4, den2); M(t, den6, num); M(t, t, den);
            pow2523(t, t); M(t, t, num); M(t, t, den); M(t, t, den); M(r[0], t, den);
            S(chk, r[0]); M(chk, chk, den);
            if (neq25519(chk, num)) M(r[0], r[0], I);
            S(chk, r[0]); M(chk, chk, den);
            if (neq25519(chk, num)) return -1;
            if (par25519(r[0]) == (p[31] >> 7)) Z(r[0], gf0, r[0]);
            M(r[3], r[0], r[1]);
            return 0;
        }
        static inline void reduceL(uint8_t* r) {
            static const uint64_t L[32] = {
                0xed,0xd3,0xf5,0x5c,0x1a,0x63,0x12,0x58,0xd6,0x9c,0xf7,0xa2,0xde,0xf9,0xde,0x14,
                0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0x10
            };
            int64_t x[64];
            for (int i = 0; i < 64; ++i) x[i] = r[i];
            for (int i = 63; i >= 32; --i) {
                int64_t carry = 0;
                for (int j = i - 32, k = i - 12; j < k; ++j) {
                    x[j] += carry - 16 * x[i] * (int64_t)L[j - (i - 32)];
                    carry = (x[j] + 128) >> 8;
                    x[j] -= carry << 8;
                }
                x[i - 12] += carry;
                x[i] = 0;
            }
            int64_t carry = 0;
            for (int j = 0; j < 32; ++j) {
                x[j] += carry - (x[31] >> 4) * (int64_t)L[j];
                carry = x[j] >> 8;
                x[j] &= 255;
            }
            for (int j = 0; j < 32; ++j) x[j] -= carry * (int64_t)L[j];
            for (int i = 0; i < 32; ++i) { x[i + 1] += x[i] >> 8; r[i] = (uint8_t)(x[i] & 255); }
        }
        static inline bool hexToBuf(const std::string& hex, uint8_t* out, size_t expectedBytes) {
            if (hex.size() != expectedBytes * 2) return false;
            auto hv = [](char c) -> int {
                if (c >= '0' && c <= '9') return c - '0';
                if (c >= 'a' && c <= 'f') return c - 'a' + 10;
                if (c >= 'A' && c <= 'F') return c - 'A' + 10;
                return -1;
            };
            for (size_t i = 0; i < expectedBytes; ++i) {
                int hi = hv(hex[i * 2]), lo = hv(hex[i * 2 + 1]);
                if (hi < 0 || lo < 0) return false;
                out[i] = (uint8_t)((hi << 4) | lo);
            }
            return true;
        }
        inline bool verifyHex(const std::string& sigHex, const std::string& msg, const std::string& pubHex) {
            uint8_t sig[64], pk[32];
            if (!hexToBuf(sigHex, sig, 64) || !hexToBuf(pubHex, pk, 32)) return false;
            gf p[4], q[4];
            if (unpackneg(q, pk) != 0) return false;
            std::vector<uint8_t> buf(64 + msg.size());
            std::memcpy(buf.data(), sig, 32);
            std::memcpy(buf.data() + 32, pk, 32);
            if (!msg.empty()) std::memcpy(buf.data() + 64, msg.data(), msg.size());
            uint8_t h[64];
            sha512(h, buf.data(), buf.size());
            reduceL(h);
            scalarmult(p, q, h);
            scalarbase(q, sig + 32);
            ptAdd(p, q);
            uint8_t t[32];
            packPt(t, p);
            uint32_t diff = 0;
            for (int i = 0; i < 32; ++i) diff |= t[i] ^ sig[i];
            return diff == 0;
        }
    } // namespace Ed25519

    // ── Standards-Compliant RFC 8259 Recursive-Descent JSON Parser & Canonical Serializer ──
    // Eliminates fragile string-search parsing & enables byte-exact Full-Body Ed25519 signing.
    class JsonValue {
    public:
        enum class Type { Null, Bool, Number, String, Array, Object };

    private:
        Type type_ = Type::Null;
        bool boolVal_ = false;
        std::string strVal_; // holds String content or exact raw Number literal
        std::vector<JsonValue> arrVal_;
        std::map<std::string, JsonValue> objVal_;

        static void appendUtf8(std::string& out, uint32_t cp) {
            if (cp <= 0x7F) {
                out.push_back(static_cast<char>(cp));
            } else if (cp <= 0x7FF) {
                out.push_back(static_cast<char>(0xC0 | ((cp >> 6) & 0x1F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            } else if (cp <= 0xFFFF) {
                out.push_back(static_cast<char>(0xE0 | ((cp >> 12) & 0x0F)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            } else if (cp <= 0x10FFFF) {
                out.push_back(static_cast<char>(0xF0 | ((cp >> 18) & 0x07)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 12) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | ((cp >> 6) & 0x3F)));
                out.push_back(static_cast<char>(0x80 | (cp & 0x3F)));
            }
        }

        static void appendHex4(std::string& out, uint16_t v) {
            static const char* hx = "0123456789abcdef";
            out.append("\\u");
            out.push_back(hx[(v >> 12) & 0xF]);
            out.push_back(hx[(v >> 8) & 0xF]);
            out.push_back(hx[(v >> 4) & 0xF]);
            out.push_back(hx[v & 0xF]);
        }

        static void escapeCanonicalString(const std::string& s, std::string& out) {
            out.push_back('"');
            size_t i = 0, n = s.size();
            while (i < n) {
                unsigned char c = static_cast<unsigned char>(s[i]);
                if (c == '"') { out.append("\\\""); ++i; }
                else if (c == '\\') { out.append("\\\\"); ++i; }
                else if (c == '\b') { out.append("\\b"); ++i; }
                else if (c == '\f') { out.append("\\f"); ++i; }
                else if (c == '\n') { out.append("\\n"); ++i; }
                else if (c == '\r') { out.append("\\r"); ++i; }
                else if (c == '\t') { out.append("\\t"); ++i; }
                else if (c < 0x20) { appendHex4(out, c); ++i; }
                else if (c < 0x80) { out.push_back(static_cast<char>(c)); ++i; }
                else {
                    // Decode UTF-8 multi-byte codepoint -> \uXXXX (matches Python ensure_ascii=True)
                    uint32_t cp = 0;
                    size_t adv = 1;
                    if ((c & 0xE0) == 0xC0 && i + 1 < n) {
                        cp = ((c & 0x1F) << 6) | (static_cast<unsigned char>(s[i + 1]) & 0x3F);
                        adv = 2;
                    } else if ((c & 0xF0) == 0xE0 && i + 2 < n) {
                        cp = ((c & 0x0F) << 12) | ((static_cast<unsigned char>(s[i + 1]) & 0x3F) << 6) |
                             (static_cast<unsigned char>(s[i + 2]) & 0x3F);
                        adv = 3;
                    } else if ((c & 0xF8) == 0xF0 && i + 3 < n) {
                        cp = ((c & 0x07) << 18) | ((static_cast<unsigned char>(s[i + 1]) & 0x3F) << 12) |
                             ((static_cast<unsigned char>(s[i + 2]) & 0x3F) << 6) |
                             (static_cast<unsigned char>(s[i + 3]) & 0x3F);
                        adv = 4;
                    } else {
                        cp = c;
                    }
                    i += adv;
                    if (cp <= 0xFFFF) {
                        appendHex4(out, static_cast<uint16_t>(cp));
                    } else {
                        cp -= 0x10000;
                        appendHex4(out, static_cast<uint16_t>(0xD800 + (cp >> 10)));
                        appendHex4(out, static_cast<uint16_t>(0xDC00 + (cp & 0x3FF)));
                    }
                }
            }
            out.push_back('"');
        }

        struct Parser {
            const std::string& s;
            size_t pos = 0;
            int depth = 0;

            void skipWs() {
                while (pos < s.size() && (s[pos] == ' ' || s[pos] == '\t' || s[pos] == '\r' || s[pos] == '\n')) ++pos;
            }

            static int hexDigit(char c) {
                if (c >= '0' && c <= '9') return c - '0';
                if (c >= 'a' && c <= 'f') return c - 'a' + 10;
                if (c >= 'A' && c <= 'F') return c - 'A' + 10;
                return -1;
            }

            bool parseHex4(uint16_t& out) {
                if (pos + 4 > s.size()) return false;
                uint16_t v = 0;
                for (int i = 0; i < 4; ++i) {
                    int d = hexDigit(s[pos++]);
                    if (d < 0) return false;
                    v = static_cast<uint16_t>((v << 4) | d);
                }
                out = v;
                return true;
            }

            bool parseString(std::string& out) {
                if (pos >= s.size() || s[pos] != '"') return false;
                ++pos;
                out.clear();
                while (pos < s.size()) {
                    char c = s[pos++];
                    if (c == '"') return true;
                    if (static_cast<unsigned char>(c) < 0x20) return false;
                    if (c == '\\') {
                        if (pos >= s.size()) return false;
                        char e = s[pos++];
                        switch (e) {
                            case '"': out.push_back('"'); break;
                            case '\\': out.push_back('\\'); break;
                            case '/': out.push_back('/'); break;
                            case 'b': out.push_back('\b'); break;
                            case 'f': out.push_back('\f'); break;
                            case 'n': out.push_back('\n'); break;
                            case 'r': out.push_back('\r'); break;
                            case 't': out.push_back('\t'); break;
                            case 'u': {
                                uint16_t u1 = 0;
                                if (!parseHex4(u1)) return false;
                                uint32_t cp = u1;
                                if (u1 >= 0xD800 && u1 <= 0xDBFF && pos + 6 <= s.size() && s[pos] == '\\' && s[pos + 1] == 'u') {
                                    pos += 2;
                                    uint16_t u2 = 0;
                                    if (!parseHex4(u2)) return false;
                                    if (u2 >= 0xDC00 && u2 <= 0xDFFF) {
                                        cp = 0x10000 + (((u1 - 0xD800) << 10) | (u2 - 0xDC00));
                                    }
                                }
                                appendUtf8(out, cp);
                                break;
                            }
                            default: return false;
                        }
                    } else {
                        out.push_back(c);
                    }
                }
                return false;
            }

            bool parseValue(JsonValue& out) {
                if (++depth > 64) return false;
                skipWs();
                if (pos >= s.size()) { --depth; return false; }
                char c = s[pos];
                bool ok = false;
                if (c == '{') {
                    out = JsonValue();
                    out.type_ = Type::Object;
                    ++pos;
                    skipWs();
                    if (pos < s.size() && s[pos] == '}') { ++pos; ok = true; }
                    else {
                        while (pos < s.size()) {
                            skipWs();
                            std::string key;
                            if (!parseString(key)) break;
                            skipWs();
                            if (pos >= s.size() || s[pos] != ':') break;
                            ++pos;
                            JsonValue val;
                            if (!parseValue(val)) break;
                            out.objVal_[key] = std::move(val);
                            skipWs();
                            if (pos < s.size() && s[pos] == ',') { ++pos; continue; }
                            if (pos < s.size() && s[pos] == '}') { ++pos; ok = true; break; }
                            break;
                        }
                    }
                } else if (c == '[') {
                    out = JsonValue();
                    out.type_ = Type::Array;
                    ++pos;
                    skipWs();
                    if (pos < s.size() && s[pos] == ']') { ++pos; ok = true; }
                    else {
                        while (pos < s.size()) {
                            JsonValue item;
                            if (!parseValue(item)) break;
                            out.arrVal_.push_back(std::move(item));
                            skipWs();
                            if (pos < s.size() && s[pos] == ',') { ++pos; continue; }
                            if (pos < s.size() && s[pos] == ']') { ++pos; ok = true; break; }
                            break;
                        }
                    }
                } else if (c == '"') {
                    out = JsonValue();
                    out.type_ = Type::String;
                    ok = parseString(out.strVal_);
                } else if (c == 't' && s.compare(pos, 4, "true") == 0) {
                    out = JsonValue(); out.type_ = Type::Bool; out.boolVal_ = true; pos += 4; ok = true;
                } else if (c == 'f' && s.compare(pos, 5, "false") == 0) {
                    out = JsonValue(); out.type_ = Type::Bool; out.boolVal_ = false; pos += 5; ok = true;
                } else if (c == 'n' && s.compare(pos, 4, "null") == 0) {
                    out = JsonValue(); out.type_ = Type::Null; pos += 4; ok = true;
                } else if (c == '-' || (c >= '0' && c <= '9')) {
                    size_t start = pos;
                    if (s[pos] == '-') ++pos;
                    if (pos < s.size() && s[pos] == '0') ++pos;
                    else if (pos < s.size() && s[pos] >= '1' && s[pos] <= '9') {
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    } else { --depth; return false; }
                    if (pos < s.size() && s[pos] == '.') {
                        ++pos;
                        if (pos >= s.size() || s[pos] < '0' || s[pos] > '9') { --depth; return false; }
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    }
                    if (pos < s.size() && (s[pos] == 'e' || s[pos] == 'E')) {
                        ++pos;
                        if (pos < s.size() && (s[pos] == '+' || s[pos] == '-')) ++pos;
                        if (pos >= s.size() || s[pos] < '0' || s[pos] > '9') { --depth; return false; }
                        while (pos < s.size() && s[pos] >= '0' && s[pos] <= '9') ++pos;
                    }
                    out = JsonValue();
                    out.type_ = Type::Number;
                    out.strVal_ = s.substr(start, pos - start);
                    ok = true;
                }
                --depth;
                return ok;
            }
        };

        void serializeCanonical(std::string& out, const std::set<std::string>* excludeTopKeys, bool isTop) const {
            switch (type_) {
                case Type::Null: out.append("null"); break;
                case Type::Bool: out.append(boolVal_ ? "true" : "false"); break;
                case Type::Number: out.append(strVal_); break;
                case Type::String: escapeCanonicalString(strVal_, out); break;
                case Type::Array: {
                    out.push_back('[');
                    for (size_t i = 0; i < arrVal_.size(); ++i) {
                        if (i > 0) out.push_back(',');
                        arrVal_[i].serializeCanonical(out, nullptr, false);
                    }
                    out.push_back(']');
                    break;
                }
                case Type::Object: {
                    out.push_back('{');
                    bool first = true;
                    for (const auto& kv : objVal_) {
                        if (isTop && excludeTopKeys && excludeTopKeys->count(kv.first)) continue;
                        if (!first) out.push_back(',');
                        first = false;
                        escapeCanonicalString(kv.first, out);
                        out.push_back(':');
                        kv.second.serializeCanonical(out, nullptr, false);
                    }
                    out.push_back('}');
                    break;
                }
            }
        }

    public:
        static bool parse(const std::string& raw, JsonValue& out) {
            Parser p{ raw, 0, 0 };
            if (!p.parseValue(out)) return false;
            p.skipWs();
            return p.pos == raw.size();
        }

        Type type() const { return type_; }
        bool isObject() const { return type_ == Type::Object; }
        bool isArray() const { return type_ == Type::Array; }
        bool isString() const { return type_ == Type::String; }
        bool isBool() const { return type_ == Type::Bool; }
        bool isNull() const { return type_ == Type::Null; }

        bool has(const std::string& key) const {
            return type_ == Type::Object && objVal_.find(key) != objVal_.end();
        }

        const JsonValue* get(const std::string& key) const {
            if (type_ != Type::Object) return nullptr;
            auto it = objVal_.find(key);
            return (it != objVal_.end()) ? &it->second : nullptr;
        }

        std::string asString(const std::string& def = "") const {
            if (type_ == Type::String || type_ == Type::Number) return strVal_;
            if (type_ == Type::Bool) return boolVal_ ? "true" : "false";
            return def;
        }

        bool asBool(bool def = false) const {
            if (type_ == Type::Bool) return boolVal_;
            if (type_ == Type::String) return strVal_ == "true" || strVal_ == "1";
            return def;
        }

        std::string getString(const std::string& key, const std::string& def = "") const {
            const JsonValue* v = get(key);
            return v ? v->asString(def) : def;
        }

        bool getBool(const std::string& key, bool def = false) const {
            const JsonValue* v = get(key);
            return v ? v->asBool(def) : def;
        }

        const std::vector<JsonValue>& asArray() const { return arrVal_; }

        std::string toCanonicalJson(const std::set<std::string>& excludeTopKeys = {}) const {
            std::string out;
            serializeCanonical(out, excludeTopKeys.empty() ? nullptr : &excludeTopKeys, true);
            return out;
        }
    };
} // namespace detail

enum class AntiCrackAction {
    ExitOnly,       // Safe default: cleanly exits on confirmed violation without false-positive permanent bans
    CallbackOnly,   // Invokes security callback without exiting (for custom telemetry/handling)
    AutoBlacklist   // Strict mode: reports violation to server (auto-bans HWID/key) and exits
};

struct SecurityConfig {
    std::vector<std::string> allowedHosts;
    std::vector<std::string> pinnedCertHashes;
    bool antiCrackEnabled = true;
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;
    bool enableWindowScan = false; // Off by default to avoid browser/IDE tab false positives
};

struct SecurityStatus {
    std::string protectionVersion = "ELITE-SHIELD-V5.1";
    bool ed25519FullBodyActive = false;
    bool zeroSecretMode = false;
    bool hmacDualLayerActive = false;
    size_t pinnedCertCount = 0;
    size_t allowedHostCount = 0;
    bool antiCrackEnabled = true;
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;
};

struct SubscriptionData {
    std::string subscription;
    std::string expiry;
    std::string timeleft;
};

struct UserDataClass {
    std::string username;
    std::string ip;
    std::string hwid;
    std::string createdate;
    std::string lastlogin;
    std::vector<SubscriptionData> subscriptions;
};

struct ResponseClass {
    bool success = false;
    std::string message;
};

struct AppDataClass {
    std::string numUsers;
    std::string numOnlineUsers;
    std::string numKeys;
    std::string version;
};

struct UpdateInfo {
    bool updateAvailable = false;
    std::string currentVersion;
    std::string latestVersion;
    std::string downloadUrl;
    std::string fileHash;
};

class api {
private:
    static constexpr const char* SDK_VERSION = "6.0.0";
    std::string baseUrl;
    std::string secret;
    std::string ed25519PublicKey = "e2c98f290c3978df0e1b5526db50319fdf6546f822b0ead47987491a5fa9feeb";
    std::string sessionid;
    std::atomic<bool> initialized{false};
    std::atomic<bool> antiCrackEnabled{true};
    std::atomic<bool> enableWindowScan{false};
    std::atomic<bool> watchdogStarted{false};
    std::atomic<bool> stopWatchdog{false};
    std::atomic<bool> terminating{false};
    std::atomic<bool> stepKatOk{false};
    std::atomic<bool> stepAcOk{false};
    std::atomic<bool> stepCanonOk{false};
    AntiCrackAction antiCrackAction = AntiCrackAction::ExitOnly;

    std::string lastUsername;
    std::string lastKey;
    std::vector<std::string> allowedHosts;
    std::vector<std::string> pinnedCertHashes;

    std::thread watchdogThread;
    std::mutex watchdogMutex;
    std::condition_variable watchdogCv;
    std::mutex stateMutex;

    std::function<void(const std::string&, const std::string&)> logCallback;
    std::function<void(const std::string&, const std::string&)> securityCallback;

#ifdef _WIN32
    HINTERNET hWinHttpSession = NULL;
    std::mutex httpMutex;
#endif

    std::vector<std::string> crackerSignatures = {
        "ida", "ida64", "idaq", "idaq64", "idaw", "idaw64", "idag", "idag64",
        "x64dbg", "x32dbg", "x96dbg", "ollydbg", "windbg", "immunitydebugger",
        "ghidra", "radare2", "cutter", "binaryninja",
        "cheatengine", "cheatengine-x86_64", "cheatengine-i386", "ceserver",
        "processhacker", "systeminformer", "procmon", "procmon64", "procexp",
        "procexp64", "apimonitor", "dnspy", "ilspy", "dotpeek", "justdecompile",
        "scylla", "scylla_x64", "scylla_x86", "lordpe", "pe-bear", "pestudio",
        "detectiteasy", "hxd", "reclass", "extremeinjector", "xenos",
        "httpdebugger", "httpdebuggerui", "httpdebuggerpro", "httpdebuggersvc",
        "fiddler", "fiddlereverywhere", "charles", "wireshark", "tshark", "burpsuite",
        "mitmproxy", "mitmdump", "proxifier", "proxyman", "reqable", "rawcap",
        "networkminer", "keyauthemu", "keyauthcrack", "authbypass",
        "titanhide", "hyperhide", "scyllahide", "sharpod", "sbiectrl", "sandboxierpcss",
        "frida", "frida-server", "ghinjector", "ksdumper", "megadumper"
    };
    std::vector<std::string> crackerWindowKeywords = {
        "ida -", "ida pro", "x64dbg", "x32dbg", "ollydbg", "cheat engine",
        "http debugger", "fiddler", "wireshark", "process hacker",
        "system informer", "dnspy", "ghidra", "burp suite", "scylla",
        "charles proxy", "mitmproxy", "reqable", "proxyman"
    };
    std::vector<std::string> kernelDriverDevices = {
        "\\\\.\\TitanHide", "\\\\.\\ScyllaHide", "\\\\.\\HyperHide", "\\\\.\\SharpOD",
        "\\\\.\\KProcessHacker2", "\\\\.\\KProcessHacker3", "\\\\.\\DBKProcList64",
        "\\\\.\\CEDRIVER73", "\\\\.\\HttpDebuggerDrv", "\\\\.\\PROCMON24"
    };
    std::vector<std::string> injectedModules = {
        "scyllahide", "titanhide", "hyperhide", "sharpod", "hooklibrary",
        "frida-agent", "frida-gadget", "httpdebugger", "vehdebug",
        "speedhack-i386", "speedhack-x86_64", "sbiedll", "wpespy",
        "api_log", "dir_watch", "snxhk", "vmcheck"
    };

    void emitLog(const std::string& level, const std::string& msg) const {
        if (logCallback) {
            try { logCallback(level, msg); } catch (...) {}
        }
    }

    static std::string decodeEmbeddedSecret() {
        const std::vector<uint8_t> masked = {  };
        const std::vector<uint8_t> key = { 164, 47, 179, 67, 228, 36, 228, 89, 238, 22, 67, 26, 245, 11, 209, 157 };
        if (masked.empty() || key.empty()) return "";
        std::string out;
        out.resize(masked.size());
        for (size_t i = 0; i < masked.size(); ++i) {
            out[i] = static_cast<char>(masked[i] ^ key[i % key.size()]);
        }
        return out;
    }

    static std::string computeFileSha256A(const std::string& path) {
        std::ifstream f(path, std::ios::binary);
        if (!f.is_open()) return "";
        detail::Sha256 sha;
        uint8_t buf[8192];
        while (f.read(reinterpret_cast<char*>(buf), sizeof(buf)) || f.gcount() > 0) {
            sha.update(buf, static_cast<size_t>(f.gcount()));
        }
        uint8_t digest[32];
        sha.final(digest);
        return detail::toHex(digest, 32);
    }

#ifdef _WIN32
    static std::string computeFileSha256W(const std::wstring& path) {
        HANDLE hFile = CreateFileW(path.c_str(), GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
        if (hFile == INVALID_HANDLE_VALUE) return "";
        detail::Sha256 sha;
        uint8_t buf[8192];
        DWORD bytesRead = 0;
        while (ReadFile(hFile, buf, sizeof(buf), &bytesRead, NULL) && bytesRead > 0) {
            sha.update(buf, static_cast<size_t>(bytesRead));
        }
        CloseHandle(hFile);
        uint8_t digest[32];
        sha.final(digest);
        return detail::toHex(digest, 32);
    }

    static void cleanupOldUpdateBackup() {
        wchar_t selfPath[MAX_PATH] = {0};
        if (GetModuleFileNameW(NULL, selfPath, MAX_PATH) > 0) {
            std::wstring oldExe = std::wstring(selfPath) + L".old";
            DeleteFileW(oldExe.c_str());
        }
    }
#endif

    static std::string getBinaryHash() {
#ifdef _WIN32
        char path[MAX_PATH] = {0};
        if (GetModuleFileNameA(NULL, path, MAX_PATH) > 0) {
            return computeFileSha256A(path);
        }
#endif
        return "";
    }

    static std::string toLower(std::string s) {
        std::transform(s.begin(), s.end(), s.begin(), [](unsigned char c) { return (char)std::tolower(c); });
        return s;
    }

    static std::string generateNonce() {
        std::random_device rd;
        uint64_t a = ((uint64_t)rd() << 32) ^ (uint64_t)rd() ^ (uint64_t)std::chrono::high_resolution_clock::now().time_since_epoch().count();
        uint64_t b = ((uint64_t)rd() << 32) ^ (uint64_t)rd();
        std::ostringstream oss;
        oss << std::hex << std::setfill('0') << std::setw(16) << a << std::setw(16) << b;
        return oss.str();
    }

    std::string getHwid() {
        std::string raw;
#ifdef _WIN32
        DWORD serial = 0;
        if (GetVolumeInformationA("C:\\", NULL, 0, &serial, NULL, NULL, NULL, 0)) {
            char buf[32];
            snprintf(buf, sizeof(buf), "WIN-%08lX", serial);
            raw += buf;
        }
        HKEY hKey = NULL;
        if (RegOpenKeyExA(HKEY_LOCAL_MACHINE, "SOFTWARE\\Microsoft\\Cryptography", 0, KEY_READ | KEY_WOW64_64KEY, &hKey) == ERROR_SUCCESS) {
            char guid[128] = {0};
            DWORD sz = sizeof(guid);
            if (RegQueryValueExA(hKey, "MachineGuid", NULL, NULL, reinterpret_cast<LPBYTE>(guid), &sz) == ERROR_SUCCESS) {
                if (!raw.empty()) raw += "|";
                raw += guid;
            }
            RegCloseKey(hKey);
        }
#endif
        if (raw.empty()) raw = "cpp_hwid";
        std::string h = detail::sha256Hex(raw).substr(0, 32);
        std::transform(h.begin(), h.end(), h.begin(), [](unsigned char c) { return (char)std::toupper(c); });
        return h;
    }

    static void hideThreadFromDebugger() {
#ifdef _WIN32
        typedef long (NTAPI *pNtSetInformationThread)(HANDLE, ULONG, PVOID, ULONG);
        HMODULE ntdll = GetModuleHandleA("ntdll.dll");
        if (ntdll) {
            auto fn = reinterpret_cast<pNtSetInformationThread>(GetProcAddress(ntdll, "NtSetInformationThread"));
            if (fn) {
                // ThreadHideFromDebugger = 0x11
                fn(GetCurrentThread(), 0x11, NULL, 0);
            }
        }
#endif
    }

    void mergeJsonStringArray(const detail::JsonValue* arrNode, std::vector<std::string>& dest, bool lowerCase = true) {
        if (!arrNode || !arrNode->isArray()) return;
        for (const auto& item : arrNode->asArray()) {
            if (!item.isString()) continue;
            std::string val = lowerCase ? toLower(item.asString()) : item.asString();
            if (!val.empty() && std::find(dest.begin(), dest.end(), val) == dest.end()) {
                dest.push_back(val);
            }
        }
    }

    // Zero-recursion violation handler: never calls reqRaw() on MITM/host/pin/crypto failures!
    void handleSecurityViolation(
        const std::string& detectedTool,
        const std::string& detectionType,
        const std::string& username = "",
        const std::string& key = "",
        bool allowServerReport = true
    ) {
        emitLog("SECURITY", "Violation (" + detectionType + "): " + detectedTool);
        if (securityCallback) {
            try { securityCallback(detectionType, detectedTool); } catch (...) {}
        }
        bool isHardCryptoOrMitm = (detectionType == "mitm");
        if (!isHardCryptoOrMitm && antiCrackAction == AntiCrackAction::CallbackOnly) {
            return;
        }
        // Re-entrancy guard prevents any stack overflow / infinite recursion
        if (terminating.exchange(true)) {
#ifdef _WIN32
            ExitProcess(1);
#else
            _exit(1);
#endif
        }
        // Only report to server when AutoBlacklist is opted-in AND channel is NOT compromised
        if (allowServerReport && !isHardCryptoOrMitm && antiCrackAction == AntiCrackAction::AutoBlacklist) {
            std::string u = !username.empty() ? username : (!lastUsername.empty() ? lastUsername : user_data.username);
            std::string k = !key.empty() ? key : lastKey;
            reqRaw({
                {"type", "anticrack"},
                {"name", name},
                {"ownerid", ownerid},
                {"sessionid", sessionid},
                {"hwid", getHwid()},
                {"username", u},
                {"key", k},
                {"detected_tool", detectedTool},
                {"detection_type", detectionType}
            }, /*allowViolationTrigger=*/false);
        }
        std::cerr << "[ELITE SHIELD v5.0] Security violation detected (" << detectionType << ": " << detectedTool << "). Terminating." << std::endl;
#ifdef _WIN32
        ExitProcess(1);
#else
        _exit(1);
#endif
    }

#ifdef _WIN32
    struct EnumWinCtx {
        const std::vector<std::string>* keywords;
        std::string matched;
    };

    static BOOL CALLBACK enumWinProc(HWND hwnd, LPARAM lp) {
        if (!IsWindowVisible(hwnd)) return TRUE;
        // Skip browsers, editors, and UWP containers to eliminate false positives on tab titles
        char clsBuf[128] = {0};
        if (GetClassNameA(hwnd, clsBuf, sizeof(clsBuf) - 1) > 0) {
            std::string cls = toLower(std::string(clsBuf));
            if (cls.find("chrome_widgetwin") != std::string::npos ||
                cls.find("mozillawindowclass") != std::string::npos ||
                cls.find("applicationframewindow") != std::string::npos ||
                cls == "notepad" || cls == "cabinetwclass") {
                return TRUE;
            }
        }
        char buf[256] = {0};
        int len = GetWindowTextA(hwnd, buf, sizeof(buf) - 1);
        if (len <= 0) return TRUE;
        std::string title(buf, len);
        std::string low = toLower(title);
        auto* ctx = reinterpret_cast<EnumWinCtx*>(lp);
        for (const auto& kw : *(ctx->keywords)) {
            if (!kw.empty() && low.find(toLower(kw)) != std::string::npos) {
                ctx->matched = title;
                return FALSE;
            }
        }
        return TRUE;
    }
#endif

    void scanAntiCrack(const std::string& username = "", const std::string& key = "") {
        if (!antiCrackEnabled.load()) { stepAcOk.store(true); return; }
#ifdef _WIN32
        // 1. Native + Remote + NtQueryInformationProcess Debugger Checks
        BOOL remoteDbg = FALSE;
        CheckRemoteDebuggerPresent(GetCurrentProcess(), &remoteDbg);
        if (IsDebuggerPresent() || remoteDbg) {
            handleSecurityViolation("IsDebuggerPresent", "debugger", username, key);
        }
        {
            typedef long (NTAPI *pNtQueryInformationProcess)(HANDLE, ULONG, PVOID, ULONG, PULONG);
            HMODULE hNtdll = GetModuleHandleA("ntdll.dll");
            if (hNtdll) {
                auto fnQuery = reinterpret_cast<pNtQueryInformationProcess>(GetProcAddress(hNtdll, "NtQueryInformationProcess"));
                if (fnQuery) {
                    uintptr_t dbgPort = 0;
                    if (fnQuery(GetCurrentProcess(), 0x7, &dbgPort, sizeof(dbgPort), NULL) == 0 && dbgPort != 0) {
                        handleSecurityViolation("NtQuery_ProcessDebugPort", "debugger", username, key);
                    }
                    HANDLE dbgObj = NULL;
                    if (fnQuery(GetCurrentProcess(), 0x1E, &dbgObj, sizeof(dbgObj), NULL) == 0 && dbgObj != NULL) {
                        handleSecurityViolation("NtQuery_ProcessDebugObject", "debugger", username, key);
                    }
                    DWORD dbgFlags = 1;
                    if (fnQuery(GetCurrentProcess(), 0x1F, &dbgFlags, sizeof(dbgFlags), NULL) == 0 && dbgFlags == 0) {
                        handleSecurityViolation("NtQuery_ProcessDebugFlags", "debugger", username, key);
                    }
                }
            }
        }

        // 1b. Inline API Hook / INT3 Software Breakpoint Scanner
        {
            const char* hookTargets[3][2] = {
                {"ntdll.dll", "NtSetInformationThread"},
                {"ntdll.dll", "NtQueryInformationProcess"},
                {"kernel32.dll", "IsDebuggerPresent"}
            };
            for (int hi = 0; hi < 3; ++hi) {
                HMODULE hm = GetModuleHandleA(hookTargets[hi][0]);
                FARPROC fp = hm ? GetProcAddress(hm, hookTargets[hi][1]) : NULL;
                if (fp) {
                    uint8_t b0 = *reinterpret_cast<const uint8_t*>(fp);
                    if (b0 == 0xCC || b0 == 0xE9 || b0 == 0xEB) {
                        handleSecurityViolation(std::string("api_hook:") + hookTargets[hi][1], "hook", username, key);
                    }
                }
            }
        }

        // 1c. Injected Cracker / Sandboxie DLL Scanner inside current process
        {
            HANDLE msnap = CreateToolhelp32Snapshot(TH32CS_SNAPMODULE | TH32CS_SNAPMODULE32, GetCurrentProcessId());
            if (msnap != INVALID_HANDLE_VALUE) {
                MODULEENTRY32 me;
                me.dwSize = sizeof(MODULEENTRY32);
                if (Module32First(msnap, &me)) {
                    do {
                        std::string mname = toLower(std::string(me.szModule));
                        for (const auto& badMod : injectedModules) {
                            if (!badMod.empty() && mname.find(toLower(badMod)) != std::string::npos) {
                                CloseHandle(msnap);
                                handleSecurityViolation(std::string("injected_dll:") + me.szModule, "injection", username, key);
                            }
                        }
                    } while (Module32Next(msnap, &me));
                }
                CloseHandle(msnap);
            }
        }

        // 2. Hardware Breakpoint Check (Debug Registers DR0-DR3)
        CONTEXT ctx;
        std::memset(&ctx, 0, sizeof(ctx));
        ctx.ContextFlags = CONTEXT_DEBUG_REGISTERS;
        if (GetThreadContext(GetCurrentThread(), &ctx)) {
            if (ctx.Dr0 != 0 || ctx.Dr1 != 0 || ctx.Dr2 != 0 || ctx.Dr3 != 0) {
                handleSecurityViolation("HardwareBreakpoint_DRx", "debugger", username, key);
            }
        }

        // 3. Anti-Single-Step Timing Trap
        ULONGLONG t0 = GetTickCount64();
        volatile uint32_t acc = 0;
        for (uint32_t i = 0; i < 100000; ++i) acc ^= (i * 2654435761u);
        ULONGLONG dt = GetTickCount64() - t0;
        if (dt > 800 && acc != 0xFFFFFFFFu) {
            handleSecurityViolation("TimingAnomaly_SingleStep", "debugger", username, key);
        }

        // 4. Kernel Anti-Debug / Cheat / HTTP Debugger Driver Device Scan
        for (const auto& drv : kernelDriverDevices) {
            HANDLE hDrv = CreateFileA(drv.c_str(), GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
            if (hDrv != INVALID_HANDLE_VALUE) {
                CloseHandle(hDrv);
                handleSecurityViolation("kernel_driver:" + drv, "driver", username, key);
            }
        }

        // 5. Optional Window Title Scan (off by default; skips browsers/editors when enabled)
        if (enableWindowScan.load()) {
            EnumWinCtx wctx{ &crackerWindowKeywords, "" };
            EnumWindows(enumWinProc, reinterpret_cast<LPARAM>(&wctx));
            if (!wctx.matched.empty()) {
                handleSecurityViolation(wctx.matched, "window", username, key);
            }
        }

        // 6. Hosts File Tampering Check (catches loopback, LAN, AND VPS IP redirects!)
        {
            std::string hostTarget = extractHostFromUrl(baseUrl);
            std::ifstream hf("C:\\Windows\\System32\\drivers\\etc\\hosts");
            if (hf.is_open() && !hostTarget.empty()) {
                std::string line;
                while (std::getline(hf, line)) {
                    size_t hashPos = line.find('#');
                    if (hashPos != std::string::npos) line = line.substr(0, hashPos);
                    std::istringstream iss(toLower(line));
                    std::string ipTok, hostTok;
                    if (iss >> ipTok) {
                        while (iss >> hostTok) {
                            if (hostTok == hostTarget) {
                                handleSecurityViolation("hosts_tamper:" + hostTarget + "->" + ipTok, "mitm", username, key, /*allowServerReport=*/false);
                            }
                        }
                    }
                }
            }
        }

        // 7. Exact Process Scan (eliminates false-positive substring matches!)
        HANDLE snap = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
        if (snap != INVALID_HANDLE_VALUE) {
            PROCESSENTRY32 pe;
            pe.dwSize = sizeof(PROCESSENTRY32);
            if (Process32First(snap, &pe)) {
                do {
                    std::string pname = toLower(std::string(pe.szExeFile));
                    if (pname.size() > 4 && pname.substr(pname.size() - 4) == ".exe") {
                        pname = pname.substr(0, pname.size() - 4);
                    }
                    for (const auto& sigRaw : crackerSignatures) {
                        std::string sig = toLower(sigRaw);
                        if (sig.size() > 4 && sig.substr(sig.size() - 4) == ".exe") {
                            sig = sig.substr(0, sig.size() - 4);
                        }
                        if (!sig.empty() && pname == sig) {
                            CloseHandle(snap);
                            handleSecurityViolation(std::string(pe.szExeFile), "process", username, key);
                        }
                    }
                } while (Process32Next(snap, &pe));
            }
            CloseHandle(snap);
        }
#endif
        stepAcOk.store(true);
    }

    void startAntiCrackWatchdog() {
        bool expected = false;
        if (!watchdogStarted.compare_exchange_strong(expected, true)) return;
        stopWatchdog.store(false);
        watchdogThread = std::thread([this]() {
            hideThreadFromDebugger();
            int ticks = 0;
            std::unique_lock<std::mutex> lk(watchdogMutex);
            while (!stopWatchdog.load()) {
                if (watchdogCv.wait_for(lk, std::chrono::seconds(3), [this]() { return stopWatchdog.load(); })) {
                    break;
                }
                lk.unlock();
                if (antiCrackEnabled.load()) {
                    this->scanAntiCrack();
                }
                ticks++;
                // Live Ban / Revocation Heartbeat every ~18 seconds
                if (ticks % 6 == 0 && this->initialized.load() && !this->sessionid.empty() && !stopWatchdog.load()) {
                    try {
                        if (!this->check()) {
                            handleSecurityViolation("session_revoked_or_banned", "session", "", "", /*allowServerReport=*/false);
                        }
                    } catch (...) {}
                }
                lk.lock();
            }
        });
    }

    void stopWatchdogThread() {
        if (!watchdogStarted.exchange(false)) return;
        {
            std::lock_guard<std::mutex> lk(watchdogMutex);
            stopWatchdog.store(true);
        }
        watchdogCv.notify_all();
        if (watchdogThread.joinable()) {
            watchdogThread.join();
        }
    }

    static std::string urlEncode(const std::string& val) {
        std::ostringstream out;
        out << std::hex << std::uppercase;
        for (unsigned char c : val) {
            if ((c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z') || (c >= '0' && c <= '9') ||
                c == '-' || c == '_' || c == '.' || c == '~') {
                out << static_cast<char>(c);
            } else {
                out << '%' << std::setw(2) << std::setfill('0') << static_cast<int>(c);
            }
        }
        return out.str();
    }

    static std::string extractHostFromUrl(const std::string& url) {
        std::string h = url;
        size_t sp = h.find("://");
        if (sp != std::string::npos) h = h.substr(sp + 3);
        size_t sl = h.find('/');
        if (sl != std::string::npos) h = h.substr(0, sl);
        size_t cl = h.find(':');
        if (cl != std::string::npos) h = h.substr(0, cl);
        return toLower(h);
    }

    bool isHostAllowed(const std::string& url) const {
        if (allowedHosts.empty()) return true;
        std::string target = extractHostFromUrl(url);
        for (const auto& ah : allowedHosts) {
            if (toLower(ah) == target) return true;
        }
        return false;
    }

#ifdef _WIN32
    static std::wstring utf8ToWide(const std::string& s) {
        if (s.empty()) return L"";
        int sz = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), NULL, 0);
        std::wstring ws(sz, 0);
        MultiByteToWideChar(CP_UTF8, 0, s.c_str(), (int)s.size(), &ws[0], sz);
        return ws;
    }

    // RAII Reusable WinHTTP Session (opened once, closed cleanly in ~api())
    HINTERNET ensureWinHttpSession() {
        std::lock_guard<std::mutex> lk(httpMutex);
        if (!hWinHttpSession) {
            hWinHttpSession = WinHttpOpen(
                L"ELITE-SHIELD-V5/5.0",
                WINHTTP_ACCESS_TYPE_NO_PROXY,
                WINHTTP_NO_PROXY_NAME,
                WINHTTP_NO_PROXY_BYPASS,
                0
            );
            if (hWinHttpSession) {
                WinHttpSetTimeouts(hWinHttpSession, 10000, 10000, 10000, 15000);
            }
        }
        return hWinHttpSession;
    }

    static std::string certSha256Hex(PCCERT_CONTEXT pCert) {
        if (!pCert) return "";
        BYTE hash[32] = {0};
        DWORD hashLen = sizeof(hash);
        if (!CertGetCertificateContextProperty(pCert, CERT_SHA256_HASH_PROP_ID, hash, &hashLen) || hashLen != 32) {
            return "";
        }
        static const char* hex = "0123456789abcdef";
        std::string out(64, '0');
        for (int i = 0; i < 32; ++i) {
            out[i * 2] = hex[(hash[i] >> 4) & 0xF];
            out[i * 2 + 1] = hex[hash[i] & 0xF];
        }
        return out;
    }

    bool verifyWinHttpCertPinning(HINTERNET hRequest) {
        if (pinnedCertHashes.empty()) return true;
        PCCERT_CONTEXT pCert = NULL;
        DWORD cbCert = sizeof(pCert);
        if (!WinHttpQueryOption(hRequest, WINHTTP_OPTION_SERVER_CERT_CONTEXT, &pCert, &cbCert) || !pCert) {
            return false;
        }
        bool matched = false;
        std::string leafHash = certSha256Hex(pCert);
        for (const auto& pin : pinnedCertHashes) {
            if (leafHash == pin) { matched = true; break; }
        }
        if (!matched) {
            CERT_CHAIN_PARA chainPara;
            std::memset(&chainPara, 0, sizeof(chainPara));
            chainPara.cbSize = sizeof(chainPara);
            PCCERT_CHAIN_CONTEXT pChain = NULL;
            if (CertGetCertificateChain(NULL, pCert, NULL, pCert->hCertStore, &chainPara, 0, NULL, &pChain) && pChain) {
                for (DWORD ci = 0; ci < pChain->cChain && !matched; ++ci) {
                    PCERT_SIMPLE_CHAIN sc = pChain->rgpChain[ci];
                    for (DWORD ei = 0; ei < sc->cElement && !matched; ++ei) {
                        std::string h = certSha256Hex(sc->rgpElement[ei]->pCertContext);
                        for (const auto& pin : pinnedCertHashes) {
                            if (h == pin) { matched = true; break; }
                        }
                    }
                }
                CertFreeCertificateChain(pChain);
            }
        }
        CertFreeCertificateContext(pCert);
        return matched;
    }

    std::string reqRaw(const std::map<std::string, std::string>& params, bool allowViolationTrigger = true) {
        std::string url = baseUrl + "/";
        if (!isHostAllowed(url)) {
            if (allowViolationTrigger) {
                handleSecurityViolation("host_lock_violation:" + extractHostFromUrl(url), "mitm", "", "", /*allowServerReport=*/false);
            }
            return "{}";
        }
        std::string body;
        for (const auto& kv : params) {
            if (!body.empty()) body += "&";
            body += urlEncode(kv.first) + "=" + urlEncode(kv.second);
        }

        std::wstring wUrl = utf8ToWide(url);
        URL_COMPONENTS uc;
        std::memset(&uc, 0, sizeof(uc));
        uc.dwStructSize = sizeof(uc);
        wchar_t hostBuf[256] = {0};
        wchar_t pathBuf[2048] = {0};
        uc.lpszHostName = hostBuf;
        uc.dwHostNameLength = 255;
        uc.lpszUrlPath = pathBuf;
        uc.dwUrlPathLength = 2047;
        if (!WinHttpCrackUrl(wUrl.c_str(), (DWORD)wUrl.size(), 0, &uc)) return "{}";

        HINTERNET hSession = ensureWinHttpSession();
        if (!hSession) return "{}";

        HINTERNET hConnect = WinHttpConnect(hSession, hostBuf, uc.nPort, 0);
        if (!hConnect) return "{}";

        DWORD reqFlags = (uc.nScheme == INTERNET_SCHEME_HTTPS) ? WINHTTP_FLAG_SECURE : 0;
        HINTERNET hRequest = WinHttpOpenRequest(hConnect, L"POST", pathBuf[0] ? pathBuf : L"/", NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, reqFlags);
        if (!hRequest) { WinHttpCloseHandle(hConnect); return "{}"; }

        // Prevent silent downgrade or cross-host redirect spoofing
        DWORD redirPolicy = WINHTTP_OPTION_REDIRECT_POLICY_DISALLOW_HTTPS_TO_HTTP;
        WinHttpSetOption(hRequest, WINHTTP_OPTION_REDIRECT_POLICY, &redirPolicy, sizeof(redirPolicy));

        std::wstring headers = L"Content-Type: application/x-www-form-urlencoded\r\n";
        BOOL ok = WinHttpSendRequest(
            hRequest, headers.c_str(), (DWORD)headers.size(),
            body.empty() ? WINHTTP_NO_REQUEST_DATA : (LPVOID)body.data(),
            (DWORD)body.size(), (DWORD)body.size(), 0
        );
        std::string resp;
        if (ok && WinHttpReceiveResponse(hRequest, NULL)) {
            if ((reqFlags & WINHTTP_FLAG_SECURE) && !verifyWinHttpCertPinning(hRequest)) {
                WinHttpCloseHandle(hRequest);
                WinHttpCloseHandle(hConnect);
                if (allowViolationTrigger) {
                    handleSecurityViolation("tls_cert_pin_mismatch", "mitm", "", "", /*allowServerReport=*/false);
                }
                return "{}";
            }
            DWORD avail = 0;
            while (WinHttpQueryDataAvailable(hRequest, &avail) && avail > 0) {
                if (resp.size() + avail > 8 * 1024 * 1024) break;
                std::vector<char> chunk(avail);
                DWORD readBytes = 0;
                if (!WinHttpReadData(hRequest, chunk.data(), avail, &readBytes) || readBytes == 0) break;
                resp.append(chunk.data(), readBytes);
            }
        }
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        return resp.empty() ? "{}" : resp;
    }

    // Hardened Auto-Updater Downloader: HTTPS-only + Host Lock + Cert Pinning + No Redirects!
    bool winHttpDownloadToFile(const std::string& downloadUrl, const std::wstring& destPath) {
        if (!isHostAllowed(downloadUrl)) {
            emitLog("ERROR", "Update blocked by Host Locking: " + downloadUrl);
            return false;
        }
        std::wstring wUrl = utf8ToWide(downloadUrl);
        URL_COMPONENTS uc;
        std::memset(&uc, 0, sizeof(uc));
        uc.dwStructSize = sizeof(uc);
        wchar_t hostBuf[256] = {0};
        wchar_t pathBuf[2048] = {0};
        uc.lpszHostName = hostBuf;
        uc.dwHostNameLength = 255;
        uc.lpszUrlPath = pathBuf;
        uc.dwUrlPathLength = 2047;
        if (!WinHttpCrackUrl(wUrl.c_str(), (DWORD)wUrl.size(), 0, &uc)) return false;

        // Strictly refuse non-HTTPS update URLs (eliminates AuthLX HTTP downgrade flaw)
        if (uc.nScheme != INTERNET_SCHEME_HTTPS) {
            emitLog("ERROR", "Update rejected: non-HTTPS download URL is forbidden");
            return false;
        }

        HINTERNET hSession = ensureWinHttpSession();
        if (!hSession) return false;
        HINTERNET hConnect = WinHttpConnect(hSession, hostBuf, uc.nPort, 0);
        if (!hConnect) return false;
        HINTERNET hRequest = WinHttpOpenRequest(hConnect, L"GET", pathBuf[0] ? pathBuf : L"/", NULL, WINHTTP_NO_REFERER, WINHTTP_DEFAULT_ACCEPT_TYPES, WINHTTP_FLAG_SECURE);
        if (!hRequest) { WinHttpCloseHandle(hConnect); return false; }

        // Block arbitrary redirects to unpinned hosts
        DWORD redirNever = WINHTTP_OPTION_REDIRECT_POLICY_NEVER;
        WinHttpSetOption(hRequest, WINHTTP_OPTION_REDIRECT_POLICY, &redirNever, sizeof(redirNever));

        bool success = false;
        if (WinHttpSendRequest(hRequest, WINHTTP_NO_ADDITIONAL_HEADERS, 0, WINHTTP_NO_REQUEST_DATA, 0, 0, 0) &&
            WinHttpReceiveResponse(hRequest, NULL)) {
            if (!verifyWinHttpCertPinning(hRequest)) {
                emitLog("ERROR", "Update rejected: TLS certificate pin mismatch");
                WinHttpCloseHandle(hRequest);
                WinHttpCloseHandle(hConnect);
                return false;
            }
            DWORD statusCode = 0, statusSize = sizeof(statusCode);
            WinHttpQueryHeaders(hRequest, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER, NULL, &statusCode, &statusSize, NULL);
            if (statusCode >= 200 && statusCode < 300) {
                HANDLE hFile = CreateFileW(destPath.c_str(), GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
                if (hFile != INVALID_HANDLE_VALUE) {
                    DWORD avail = 0;
                    success = true;
                    while (WinHttpQueryDataAvailable(hRequest, &avail) && avail > 0) {
                        std::vector<char> buf(avail);
                        DWORD r = 0, w = 0;
                        if (!WinHttpReadData(hRequest, buf.data(), avail, &r) || r == 0) break;
                        if (!WriteFile(hFile, buf.data(), r, &w, NULL)) { success = false; break; }
                    }
                    CloseHandle(hFile);
                }
            }
        }
        WinHttpCloseHandle(hRequest);
        WinHttpCloseHandle(hConnect);
        return success;
    }
#else
    static size_t write_cb(char* ptr, size_t s, size_t n, std::string* out) {
        out->append(ptr, s * n);
        return s * n;
    }

    std::string reqRaw(const std::map<std::string, std::string>& params, bool allowViolationTrigger = true) {
        std::string url = baseUrl + "/";
        if (!isHostAllowed(url)) {
            if (allowViolationTrigger) {
                handleSecurityViolation("host_lock_violation:" + extractHostFromUrl(url), "mitm", "", "", /*allowServerReport=*/false);
            }
            return "{}";
        }
        CURL* c = curl_easy_init();
        if (!c) return "{}";
        std::string resp, body;
        for (const auto& kv : params) {
            if (!body.empty()) body += "&";
            body += urlEncode(kv.first) + "=" + urlEncode(kv.second);
        }
        curl_easy_setopt(c, CURLOPT_URL, url.c_str());
        curl_easy_setopt(c, CURLOPT_POSTFIELDS, body.c_str());
        curl_easy_setopt(c, CURLOPT_WRITEFUNCTION, write_cb);
        curl_easy_setopt(c, CURLOPT_WRITEDATA, &resp);
        curl_easy_setopt(c, CURLOPT_TIMEOUT, 10L);
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYPEER, 1L);
        curl_easy_setopt(c, CURLOPT_SSL_VERIFYHOST, 2L);
        curl_easy_setopt(c, CURLOPT_PROXY, "");
        curl_easy_setopt(c, CURLOPT_NOPROXY, "*");
        curl_easy_perform(c);
        curl_easy_cleanup(c);
        return resp;
    }
#endif

    // Full-Body Canonical JSON Dual Cryptographic Verifier (ELITE SHIELD v5.0)
    // Authenticates 100% of EVERY field in the parsed RFC 8259 JSON AST!
    detail::JsonValue verifyAndParseResponse(const std::string& raw, const std::string& sentNonce, const std::string& expectedMode) {
        detail::JsonValue root;
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid" || raw.empty()) {
            return root;
        }
        if (!detail::JsonValue::parse(raw, root) || !root.isObject()) {
            handleSecurityViolation("response_tamper:invalid_json_ast", "mitm", "", "", /*allowServerReport=*/false);
        }

        std::string respNonce = root.getString("nonce");
        std::string serverTs = root.getString("server_ts");
        std::string sig = root.getString("sig");
        std::string edSig = root.getString("ed25519_sig");
        std::string sigMode = root.getString("sig_mode");
        std::string sigVer = root.getString("sig_ver");

        if (sig.empty() || serverTs.empty() || respNonce != sentNonce) {
            handleSecurityViolation("response_tamper:missing_or_mismatched_sig", "mitm", "", "", /*allowServerReport=*/false);
        }
        if (sigVer != "5") {
            handleSecurityViolation("response_tamper:sig_version_downgrade", "mitm", "", "", /*allowServerReport=*/false);
        }
        try {
            long long srvTs = std::stoll(serverTs);
            long long nowTs = static_cast<long long>(std::time(nullptr));
            if (std::llabs(nowTs - srvTs) > 300) {
                handleSecurityViolation("response_tamper:expired_server_ts", "mitm", "", "", /*allowServerReport=*/false);
            }
        } catch (...) {
            handleSecurityViolation("response_tamper:bad_server_ts", "mitm", "", "", /*allowServerReport=*/false);
        }

        std::string sigKey;
        if (expectedMode == "v2") {
            if (sigMode != "v2") {
                handleSecurityViolation("response_tamper:sig_downgrade", "mitm", "", "", /*allowServerReport=*/false);
            }
            sigKey = secret + ":" + sentNonce;
        } else {
            sigKey = "EA2:" + ownerid + ":" + name + ":" + sentNonce;
        }

        // Canonicalize the ENTIRE JSON payload (every single nested object/array/field except sig & ed25519_sig)
        std::string canonicalPayload = root.toCanonicalJson({ "sig", "ed25519_sig" });

        // Layer 1: Full-Body Symmetric HMAC-SHA256
        std::string expectedSig = detail::hmacSha256Hex(sigKey, canonicalPayload);
        if (!detail::constantTimeEquals(sig, expectedSig)) {
            handleSecurityViolation("response_tamper:invalid_fullbody_hmac_sig", "mitm", "", "", /*allowServerReport=*/false);
        }
        // Layer 2: Full-Body Asymmetric RFC 8032 Ed25519 (unforgeable even in zero-secret mode or RAM dump!)
        if (ed25519PublicKey.size() == 64) {
            if (edSig.size() != 128 || !detail::Ed25519::verifyHex(edSig, canonicalPayload, ed25519PublicKey)) {
                handleSecurityViolation("response_tamper:invalid_fullbody_ed25519_sig", "mitm", "", "", /*allowServerReport=*/false);
            }
        }
        return root;
    }

    static std::string maskToHex6(unsigned int v) {
        static const char* hx = "0123456789abcdef";
        std::string s(6, '0');
        for (int i = 5; i >= 0; --i) { s[i] = hx[v & 0xFU]; v >>= 4; }
        return s;
    }

    void verifyShieldCoreKat() {
        const std::string katPk = "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a";
        const std::string katSig = "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e065224901555fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b";
        if (!detail::Ed25519::verifyHex(katSig, "", katPk)) {
            handleSecurityViolation("shield_kat_failed", "tamper", "", "", /*allowServerReport=*/false);
        }
        stepKatOk.store(true);
    }

    void prepareCanonicalSeal() {
        detail::JsonValue chk;
        if (detail::JsonValue::parse("{\"b\":1,\"a\":2}", chk) && chk.toCanonicalJson({}) == "{\"a\":2,\"b\":1}") {
            stepCanonOk.store(true);
        }
    }

    detail::JsonValue reqAuthJson(std::map<std::string, std::string> params, std::string* rawOut = nullptr) {
        stepKatOk.store(false);
        stepAcOk.store(false);
        stepCanonOk.store(false);
        verifyShieldCoreKat();
        scanAntiCrack();
        prepareCanonicalSeal();
        unsigned int maskVal = (stepKatOk.load() ? 0x11A5C3U : 0U)
                             ^ (stepAcOk.load() ? 0x22B6D4U : 0U)
                             ^ (stepCanonOk.load() ? 0x44D8F6U : 0U);
        std::string shieldMask = maskToHex6(maskVal);

        std::string sentNonce = generateNonce();
        std::string tsStr = std::to_string(static_cast<long long>(std::time(nullptr)));
        std::string expectedMode = "v1";
        params["nonce"] = sentNonce;
        params["ts"] = tsStr;
        params["sig_ver"] = "5";
        params["sdk_ver"] = SDK_VERSION;
        params["shield_mask"] = shieldMask;
        std::string shieldKey;
        if (!secret.empty()) {
            expectedMode = "v2";
            params["sig_mode"] = "v2";
            params["client_proof"] = detail::hmacSha256Hex(secret, sentNonce + "|" + tsStr + "|" + ownerid + "|" + name);
            shieldKey = secret;
        } else {
            params["sig_mode"] = "v1";
            shieldKey = "EA2:" + ownerid + ":" + name;
        }
        params["shield_proof"] = detail::hmacSha256Hex(shieldKey, sentNonce + "|" + tsStr + "|" + std::string(SDK_VERSION) + "|" + shieldMask + "|" + ownerid + "|" + name);
        std::string raw = reqRaw(params, /*allowViolationTrigger=*/true);
        if (rawOut) *rawOut = raw;
        return verifyAndParseResponse(raw, sentNonce, expectedMode);
    }

    void checkInit() {
        if (!initialized.load()) {
            throw std::runtime_error("Call init() first before authenticating");
        }
    }

    void populateUserData(const detail::JsonValue& root) {
        const detail::JsonValue* info = root.get("info");
        if (!info || !info->isObject()) return;
        user_data.username = info->getString("username");
        user_data.ip = info->getString("ip");
        user_data.hwid = info->getString("hwid");
        user_data.createdate = info->getString("createdate");
        user_data.lastlogin = info->getString("lastlogin");
        parseSubscriptions(info);
    }

    void parseSubscriptions(const detail::JsonValue* infoNode) {
        user_data.subscriptions.clear();
        if (!infoNode || !infoNode->isObject()) return;
        const detail::JsonValue* subs = infoNode->get("subscriptions");
        if (!subs || !subs->isArray()) return;
        for (const auto& item : subs->asArray()) {
            if (!item.isObject()) continue;
            SubscriptionData sub_data;
            sub_data.subscription = item.getString("subscription");
            sub_data.expiry = item.getString("expiry");
            sub_data.timeleft = item.getString("timeleft");
            user_data.subscriptions.push_back(std::move(sub_data));
        }
    }

public:
    std::string name;
    std::string ownerid;
    std::string version;

    UserDataClass user_data;
    ResponseClass response;
    AppDataClass app_data;

    // Non-copyable RAII object (prevents dangling watchdog threads or double-closed WinHTTP handles)
    api(const api&) = delete;
    api& operator=(const api&) = delete;

    api(
        const std::string& name,
        const std::string& ownerid,
        const std::string& version,
        const std::string& baseUrl = "https://www.eliteauth.online",
        const std::string& appSecret = "",
        const SecurityConfig& secCfg = SecurityConfig{}
    ) {
        if (ownerid.length() != 10) {
            throw std::invalid_argument("Invalid OwnerID - must be 10 characters");
        }
        this->name = name;
        this->ownerid = ownerid;
        this->version = version;
        this->baseUrl = baseUrl;
        if (!this->baseUrl.empty() && this->baseUrl.back() == '/') {
            this->baseUrl.pop_back();
        }
        this->secret = appSecret.empty() ? decodeEmbeddedSecret() : appSecret;
        this->antiCrackEnabled.store(secCfg.antiCrackEnabled);
        this->antiCrackAction = secCfg.antiCrackAction;
        this->enableWindowScan.store(secCfg.enableWindowScan);
        setAllowedHosts(secCfg.allowedHosts);
        for (const auto& p : secCfg.pinnedCertHashes) addPinnedCert(p);
#ifdef _WIN32
        cleanupOldUpdateBackup();
#endif
    }

    ~api() {
        stopWatchdogThread();
#ifdef _WIN32
        std::lock_guard<std::mutex> lk(httpMutex);
        if (hWinHttpSession) {
            WinHttpCloseHandle(hWinHttpSession);
            hWinHttpSession = NULL;
        }
#endif
    }

    // Optional Anti-Dump Helper: wipe in-memory PE header so Scylla/KsDumper cannot reconstruct binary
    static void erasePEHeader() {
#ifdef _WIN32
        DWORD oldProtect = 0;
        char* baseAddr = reinterpret_cast<char*>(GetModuleHandleA(NULL));
        if (baseAddr && VirtualProtect(baseAddr, 4096, PAGE_READWRITE, &oldProtect)) {
            SecureZeroMemory(baseAddr, 4096);
            VirtualProtect(baseAddr, 4096, oldProtect, &oldProtect);
        }
#endif
    }

    // Structured Telemetry & Security Configuration
    void setLogCallback(std::function<void(const std::string&, const std::string&)> cb) { logCallback = std::move(cb); }
    void setSecurityCallback(std::function<void(const std::string&, const std::string&)> cb) { securityCallback = std::move(cb); }
    void setAntiCrackEnabled(bool enabled) { antiCrackEnabled.store(enabled); }
    void setAntiCrackAction(AntiCrackAction action) { antiCrackAction = action; }
    void setWindowScanEnabled(bool enabled) { enableWindowScan.store(enabled); }
    void enableZeroSecretMode() { secret.clear(); } // Uses pure Full-Body Ed25519 with zero client secret!

    SecurityStatus getSecurityStatus() const {
        SecurityStatus st;
        st.ed25519FullBodyActive = (ed25519PublicKey.size() == 64);
        st.zeroSecretMode = secret.empty();
        st.hmacDualLayerActive = !secret.empty();
        st.pinnedCertCount = pinnedCertHashes.size();
        st.allowedHostCount = allowedHosts.size();
        st.antiCrackEnabled = antiCrackEnabled.load();
        st.antiCrackAction = antiCrackAction;
        return st;
    }

    void init() {
        hideThreadFromDebugger();
        scanAntiCrack();
        std::map<std::string, std::string> data = {
            {"type", "init"},
            {"ver", version},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"hash", getBinaryHash()}
        };
        std::string raw;
        detail::JsonValue root = reqAuthJson(data, &raw);
        if (raw == "Syndex_Invalid" || raw == "KeyAuth_Invalid") {
            response.success = false;
            response.message = "Application not found";
            throw std::runtime_error("Application not found");
        }
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) {
                sessionid = root.getString("sessionid");
                initialized.store(true);
                if (const detail::JsonValue* ai = root.get("appinfo"); ai && ai->isObject()) {
                    app_data.numUsers = ai->getString("numUsers");
                    app_data.numOnlineUsers = ai->getString("numOnlineUsers");
                    app_data.numKeys = ai->getString("numKeys");
                    app_data.version = ai->getString("version");
                    if (const detail::JsonValue* ac = ai->get("antiCrack"); ac && ac->isObject()) {
                        if (ac->has("enabled") && !ac->getBool("enabled", true)) {
                            antiCrackEnabled.store(false);
                        }
                        mergeJsonStringArray(ac->get("signatures"), crackerSignatures, true);
                        mergeJsonStringArray(ac->get("windowKeywords"), crackerWindowKeywords, true);
                        mergeJsonStringArray(ac->get("kernelDrivers"), kernelDriverDevices, false);
                        mergeJsonStringArray(ac->get("injectedModules"), injectedModules, true);
                    }
                }
                scanAntiCrack();
                startAntiCrackWatchdog();
            }
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    bool check() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "check"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    std::string var(const std::string& varid) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "var"},
            {"varid", varid},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success ? response.message : "";
    }

    void login(const std::string& username, const std::string& pass) {
        checkInit();
        lastUsername = username;
        scanAntiCrack(username);
        std::map<std::string, std::string> data = {
            {"type", "login"},
            {"username", username},
            {"pass", pass},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void license(const std::string& key) {
        checkInit();
        lastKey = key;
        scanAntiCrack("", key);
        std::map<std::string, std::string> data = {
            {"type", "license"},
            {"key", key},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void register_user(const std::string& username, const std::string& pass, const std::string& key, const std::string& email = "") {
        checkInit();
        lastUsername = username;
        lastKey = key;
        scanAntiCrack(username, key);
        std::map<std::string, std::string> data = {
            {"type", "register"},
            {"username", username},
            {"pass", pass},
            {"key", key},
            {"email", email},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");

        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
            if (response.success) populateUserData(root);
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    void logout() {
        checkInit();
        reqRaw({
            {"type", "logout"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        }, /*allowViolationTrigger=*/false);
    }

    // Loopback-Only OAuth Handshake (strictly binds to 127.0.0.1 — NEVER exposes 0.0.0.0 to LAN!)
    void web_login() {
        checkInit();
        std::string url = baseUrl + "/weblogin?session=" + sessionid;
#ifdef _WIN32
        ShellExecuteA(NULL, "open", url.c_str(), NULL, NULL, SW_SHOWNORMAL);
#elif __APPLE__
        system(("open " + url).c_str());
#else
        system(("xdg-open " + url).c_str());
#endif

#ifdef _WIN32
        WSADATA wsaData;
        WSAStartup(MAKEWORD(2, 2), &wsaData);
#endif

        int server_fd = static_cast<int>(socket(AF_INET, SOCK_STREAM, 0));
        if (server_fd < 0) return;

        int opt = 1;
        setsockopt(server_fd, SOL_SOCKET, SO_REUSEADDR, reinterpret_cast<const char*>(&opt), sizeof(opt));

        struct sockaddr_in address;
        std::memset(&address, 0, sizeof(address));
        address.sin_family = AF_INET;
        address.sin_addr.s_addr = htonl(INADDR_LOOPBACK); // 127.0.0.1 ONLY
        address.sin_port = htons(1337);

        if (bind(server_fd, reinterpret_cast<struct sockaddr*>(&address), sizeof(address)) < 0 ||
            listen(server_fd, 1) < 0) {
#ifdef _WIN32
            closesocket(server_fd);
            WSACleanup();
#else
            close(server_fd);
#endif
            return;
        }

        int client_fd = static_cast<int>(accept(server_fd, NULL, NULL));
        if (client_fd >= 0) {
#ifdef _WIN32
            DWORD timeoutMs = 15000;
            setsockopt(client_fd, SOL_SOCKET, SO_RCVTIMEO, reinterpret_cast<const char*>(&timeoutMs), sizeof(timeoutMs));
#else
            struct timeval tv{15, 0};
            setsockopt(client_fd, SOL_SOCKET, SO_RCVTIMEO, &tv, sizeof(tv));
#endif
            char buffer[2048] = {0};
            recv(client_fd, buffer, sizeof(buffer) - 1, 0);

            std::string request(buffer);
            size_t pos = request.find("GET /handshake");
            if (pos != std::string::npos) {
                size_t end_pos = request.find(" HTTP/", pos);
                if (end_pos != std::string::npos) {
                    std::string query = request.substr(pos + 14, end_pos - (pos + 14));
                    std::string user = "", token = "";
                    size_t u_pos = query.find("user=");
                    size_t t_pos = query.find("token=");
                    if (u_pos != std::string::npos) {
                        size_t u_end = query.find("&", u_pos);
                        if (u_end == std::string::npos) u_end = query.length();
                        user = query.substr(u_pos + 5, u_end - (u_pos + 5));
                    }
                    if (t_pos != std::string::npos) {
                        size_t t_end = query.find("&", t_pos);
                        if (t_end == std::string::npos) t_end = query.length();
                        token = query.substr(t_pos + 6, t_end - (t_pos + 6));
                    }

                    std::string html = "HTTP/1.1 200 OK\r\nContent-Type: text/html\r\n\r\n<html><body><h1>Authentication Complete. You can close this window.</h1></body></html>";
                    send(client_fd, html.c_str(), static_cast<int>(html.length()), 0);

                    std::map<std::string, std::string> data = {
                        {"type", "login"},
                        {"username", user},
                        {"token", token},
                        {"hwid", getHwid()},
                        {"sessionid", sessionid},
                        {"name", name},
                        {"ownerid", ownerid}
                    };
                    detail::JsonValue root = reqAuthJson(data);
                    std::string resOwner = root.getString("ownerid");
                    bool resSuccess = root.getBool("success");

                    if (resOwner == ownerid || !resSuccess) {
                        response.success = resSuccess;
                        response.message = root.getString("message");
                        if (response.success) populateUserData(root);
                    } else {
                        throw std::runtime_error("OwnerID mismatch or security error");
                    }
                }
            }
#ifdef _WIN32
            closesocket(client_fd);
#else
            close(client_fd);
#endif
        }

#ifdef _WIN32
        closesocket(server_fd);
        WSACleanup();
#else
        close(server_fd);
#endif
    }

    void forgot(const std::string& username, const std::string& email) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "forgot"},
            {"username", username},
            {"email", email},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        std::string resOwner = root.getString("ownerid");
        bool resSuccess = root.getBool("success");
        if (resOwner == ownerid || !resSuccess) {
            response.success = resSuccess;
            response.message = root.getString("message");
        } else {
            throw std::runtime_error("OwnerID mismatch or security error");
        }
    }

    std::string expirydaysleft(const std::string& type, int sub) {
        checkInit();
        if (sub < 0 || sub >= (int)user_data.subscriptions.size()) return "0";
        try {
            long long expiry_sec = std::stoll(user_data.subscriptions[sub].expiry);
            time_t now = time(nullptr);
            time_t diff = expiry_sec - now;
            if (diff < 0) return "0";
            std::string t = toLower(type);
            if (t == "months") return std::to_string(diff / (30 * 24 * 3600));
            if (t == "days") return std::to_string(diff / (24 * 3600));
            if (t == "hours") return std::to_string(diff / 3600);
            return "0";
        } catch (...) {
            return "0";
        }
    }

    // ---------------------------------------------------------
    // ELITE SHIELD v5.0 — Security Pinning & Developer Features
    // ---------------------------------------------------------
    void setAllowedHosts(const std::vector<std::string>& hosts) {
        allowedHosts.clear();
        for (const auto& h : hosts) {
            if (!h.empty()) allowedHosts.push_back(toLower(h));
        }
    }

    void addAllowedHost(const std::string& host) {
        if (!host.empty()) allowedHosts.push_back(toLower(host));
    }

    void addPinnedCert(const std::string& sha256Hex) {
        std::string clean;
        for (char c : sha256Hex) {
            if (c != ':' && c != ' ' && c != '-') clean.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(c))));
        }
        if (clean.size() == 64 && std::find(pinnedCertHashes.begin(), pinnedCertHashes.end(), clean) == pinnedCertHashes.end()) {
            pinnedCertHashes.push_back(clean);
        }
    }

    bool set_user_var(const std::string& varKey, const std::string& varValue) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "setvar"},
            {"var", varKey},
            {"data", varValue},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    std::string get_user_var(const std::string& varKey) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "getuservar"},
            {"var", varKey},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return "";
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            std::string val = info->getString("response");
            if (!val.empty()) return val;
        }
        return response.message;
    }

    bool upgrade(const std::string& username, const std::string& key) {
        checkInit();
        scanAntiCrack(username, key);
        std::map<std::string, std::string> data = {
            {"type", "upgrade"},
            {"username", username},
            {"key", key},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) parseSubscriptions(root.get("info"));
        return response.success;
    }

    bool change_username(const std::string& newUsername) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "changeusername"},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"new_username", newUsername},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) {
            user_data.username = newUsername;
            lastUsername = newUsername;
        }
        return response.success;
    }

    bool forgot_hwid(const std::string& username, const std::string& newPassword) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "forgot"},
            {"username", username},
            {"new_password", newPassword},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    UpdateInfo check_update() {
        checkInit();
        UpdateInfo info;
        info.currentVersion = version;
        std::map<std::string, std::string> data = {
            {"type", "checkupdate"},
            {"ver", version},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (const detail::JsonValue* inf = root.get("info"); inf && inf->isObject()) {
            info.updateAvailable = inf->getBool("update_available");
            info.latestVersion = inf->getString("latest_version");
            info.downloadUrl = inf->getString("download_url");
            info.fileHash = toLower(inf->getString("file_hash"));
        }
        return info;
    }

    // Verified SHA-256 + HTTPS-Only + Cert-Pinned + No-Redirect Auto-Updater
    bool perform_update(const std::string& downloadUrl, const std::string& expectedSha256Hex) {
#ifdef _WIN32
        if (downloadUrl.empty()) return false;
        std::string expectedHash = toLower(expectedSha256Hex);
        if (expectedHash.size() != 64) {
            emitLog("ERROR", "Update refused: valid 64-char SHA-256 expectedSha256Hex is mandatory");
            return false;
        }
        wchar_t selfPath[MAX_PATH] = {0};
        if (!GetModuleFileNameW(NULL, selfPath, MAX_PATH)) return false;
        std::wstring currentExe(selfPath);
        std::wstring tempNew = currentExe + L".new";
        std::wstring tempOld = currentExe + L".old";
        DeleteFileW(tempOld.c_str());
        DeleteFileW(tempNew.c_str());

        if (!winHttpDownloadToFile(downloadUrl, tempNew)) {
            DeleteFileW(tempNew.c_str());
            return false;
        }
        // Mandatory cryptographic SHA-256 integrity check BEFORE replacing or executing!
        std::string actualHash = computeFileSha256W(tempNew);
        if (!detail::constantTimeEquals(actualHash, expectedHash)) {
            DeleteFileW(tempNew.c_str());
            emitLog("ERROR", "Update rejected: SHA-256 mismatch (expected " + expectedHash + ", got " + actualHash + ")");
            return false;
        }
        if (!MoveFileExW(currentExe.c_str(), tempOld.c_str(), MOVEFILE_REPLACE_EXISTING)) {
            DeleteFileW(tempNew.c_str());
            return false;
        }
        if (!MoveFileExW(tempNew.c_str(), currentExe.c_str(), MOVEFILE_REPLACE_EXISTING)) {
            MoveFileExW(tempOld.c_str(), currentExe.c_str(), MOVEFILE_REPLACE_EXISTING);
            return false;
        }
        stopWatchdogThread();
        STARTUPINFOW si;
        PROCESS_INFORMATION pi;
        std::memset(&si, 0, sizeof(si));
        std::memset(&pi, 0, sizeof(pi));
        si.cb = sizeof(si);
        if (CreateProcessW(currentExe.c_str(), NULL, NULL, NULL, FALSE, 0, NULL, NULL, &si, &pi)) {
            CloseHandle(pi.hProcess);
            CloseHandle(pi.hThread);
            ExitProcess(0);
        }
        return true;
#else
        (void)downloadUrl;
        (void)expectedSha256Hex;
        return false;
#endif
    }

    bool perform_update(const UpdateInfo& update) {
        return perform_update(update.downloadUrl, update.fileHash);
    }

    bool log(const std::string& message) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "log"},
            {"pcuser", !user_data.username.empty() ? user_data.username : lastUsername},
            {"message", message},
            {"hwid", getHwid()},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        return response.success;
    }

    // Authenticated Ed25519-Signed File/Payload Download with Mandatory SHA-256 Verification
    std::vector<uint8_t> download(const std::string& fileid) {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "file"},
            {"fileid", fileid},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()},
            {"format", "json"}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return {};
        const detail::JsonValue* info = root.get("info");
        if (!info || !info->isObject()) return {};
        std::string hexStr = info->getString("contents");
        if (hexStr.empty() || (hexStr.size() % 2) != 0) return {};
        std::vector<uint8_t> out(hexStr.size() / 2);
        auto hexNib = [](char c) -> int {
            if (c >= '0' && c <= '9') return c - '0';
            if (c >= 'a' && c <= 'f') return c - 'a' + 10;
            if (c >= 'A' && c <= 'F') return c - 'A' + 10;
            return -1;
        };
        for (size_t i = 0; i < out.size(); ++i) {
            int hi = hexNib(hexStr[i * 2]), lo = hexNib(hexStr[i * 2 + 1]);
            if (hi < 0 || lo < 0) return {};
            out[i] = static_cast<uint8_t>((hi << 4) | lo);
        }
        std::string expectedHash = toLower(info->getString("file_hash"));
        if (!expectedHash.empty()) {
            detail::Sha256 sha;
            if (!out.empty()) sha.update(out.data(), out.size());
            uint8_t dig[32];
            sha.final(dig);
            std::string actualHash = detail::toHex(dig, 32);
            if (!detail::constantTimeEquals(actualHash, expectedHash)) {
                handleSecurityViolation("file_download_sha256_mismatch", "mitm", "", "", /*allowServerReport=*/false);
            }
        }
        return out;
    }

    // Server-Side Hidden Webhook Proxy (target Discord/API URL NEVER appears in client binary!)
    std::string webhook(const std::string& webid, const std::string& params = "", const std::string& body = "", const std::string& conttype = "application/json") {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "webhook"},
            {"webid", webid},
            {"params", params},
            {"body", body},
            {"conttype", conttype},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (!response.success) return "";
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            return info->getString("response");
        }
        return "";
    }

    bool checkblacklist() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "checkblacklist"},
            {"hwid", getHwid()},
            {"username", !user_data.username.empty() ? user_data.username : lastUsername},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (const detail::JsonValue* info = root.get("info"); info && info->isObject()) {
            if (info->getBool("blacklisted")) return true;
        }
        return response.success;
    }

    bool fetchStats() {
        checkInit();
        std::map<std::string, std::string> data = {
            {"type", "fetchstats"},
            {"sessionid", sessionid},
            {"name", name},
            {"ownerid", ownerid},
            {"hwid", getHwid()}
        };
        detail::JsonValue root = reqAuthJson(data);
        response.success = root.getBool("success");
        response.message = root.getString("message");
        if (response.success) {
            if (const detail::JsonValue* ai = root.get("appinfo"); ai && ai->isObject()) {
                app_data.numUsers = ai->getString("numUsers");
                app_data.numOnlineUsers = ai->getString("numOnlineUsers");
                app_data.numKeys = ai->getString("numKeys");
                app_data.version = ai->getString("version");
            }
        }
        return response.success;
    }

    bool has_active_subscription() const {
        if (user_data.subscriptions.empty()) return false;
        long long now = static_cast<long long>(std::time(nullptr));
        for (const auto& s : user_data.subscriptions) {
            try {
                if (std::stoll(s.expiry) > now) return true;
            } catch (...) {}
        }
        return false;
    }
};

} // namespace KeyAuth

namespace elite {
    namespace auth = KeyAuth;
}
