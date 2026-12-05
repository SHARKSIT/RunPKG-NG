/* RunPKG-NG launcher
 *
 * Sends two embedded payloads, in this order, to the PS5 ELF loader that
 * listens on 127.0.0.1:9021:
 *
 *   1. Kstuff-NG
 *   2. (short pause)
 *   3. BackPork
 *
 * If the first payload cannot be delivered the second one is NOT sent.
 * The launcher itself shows no console notification; it only prints to
 * stdout.
 *
 * The two payloads are linked into this program unchanged (see payloads.S).
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */
#include <arpa/inet.h>
#include <errno.h>
#include <netinet/in.h>
#include <signal.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <time.h>
#include <unistd.h>

#ifndef LOADER_ADDR
#define LOADER_ADDR "127.0.0.1"
#endif
#ifndef LOADER_PORT
#define LOADER_PORT 9021
#endif
#ifndef PAUSE_MS
#define PAUSE_MS 1000 /* pause between the two payloads */
#endif
#ifndef CONNECT_TRIES
#define CONNECT_TRIES 10 /* connection attempts per payload */
#endif
#define CONNECT_RETRY_MS 300
#define CHUNK_SIZE 65536

extern const uint8_t kstuff_elf_start[];
extern const uint8_t kstuff_elf_end[];
extern const uint8_t backpork_elf_start[];
extern const uint8_t backpork_elf_end[];

static void msleep(unsigned ms) {
    struct timespec ts, rem;
    ts.tv_sec = ms / 1000;
    ts.tv_nsec = (long)(ms % 1000) * 1000000L;
    while (nanosleep(&ts, &rem) == -1 && errno == EINTR) {
        ts = rem;
    }
}

static int connect_loader(void) {
    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
#ifndef RG_HOST_TEST
    addr.sin_len = sizeof(addr); /* FreeBSD-based PS5 SDK */
#endif
    addr.sin_family = AF_INET;
    addr.sin_port = htons(LOADER_PORT);
    if (inet_pton(AF_INET, LOADER_ADDR, &addr.sin_addr) != 1) {
        return -1;
    }
    for (int attempt = 0; attempt < CONNECT_TRIES; attempt++) {
        int fd = socket(AF_INET, SOCK_STREAM, 0);
        if (fd < 0) {
            return -1;
        }
        if (connect(fd, (struct sockaddr *)&addr, sizeof(addr)) == 0) {
            return fd;
        }
        close(fd);
        msleep(CONNECT_RETRY_MS);
    }
    return -1;
}

static int send_all(int fd, const uint8_t *data, size_t size) {
    size_t sent = 0;
    while (sent < size) {
        size_t chunk = size - sent;
        if (chunk > CHUNK_SIZE) {
            chunk = CHUNK_SIZE;
        }
        ssize_t n = send(fd, data + sent, chunk, MSG_NOSIGNAL);
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        if (n == 0) {
            return -1;
        }
        sent += (size_t)n;
    }
    return 0;
}

static int send_payload(const char *name, const uint8_t *start,
                        const uint8_t *end) {
    size_t size = (size_t)(end - start);
    printf("[RunPKG-NG] sending %s (%zu bytes) to %s:%d\n", name, size,
           LOADER_ADDR, LOADER_PORT);
    int fd = connect_loader();
    if (fd < 0) {
        printf("[RunPKG-NG] cannot connect to the ELF loader\n");
        return -1;
    }
    int rc = send_all(fd, start, size);
    if (rc == 0) {
        shutdown(fd, SHUT_WR); /* tell the loader the ELF is complete */
    }
    close(fd);
    if (rc != 0) {
        printf("[RunPKG-NG] failed to send %s\n", name);
        return -1;
    }
    printf("[RunPKG-NG] %s sent\n", name);
    return 0;
}

int main(void) {
    signal(SIGPIPE, SIG_IGN);
    setvbuf(stdout, NULL, _IONBF, 0);

    if (send_payload("Kstuff-NG", kstuff_elf_start, kstuff_elf_end) != 0) {
        printf("[RunPKG-NG] BackPork not sent (Kstuff-NG failed)\n");
        return 1;
    }
    msleep(PAUSE_MS);
    if (send_payload("BackPork", backpork_elf_start, backpork_elf_end) != 0) {
        return 1;
    }
    printf("[RunPKG-NG] done\n");
    return 0;
}
