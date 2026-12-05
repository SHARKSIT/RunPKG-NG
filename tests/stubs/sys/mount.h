/* Minimal stand-ins for the FreeBSD/PS5 SDK headers, used ONLY to
 * syntax-check BackPork on a Linux host. */
#pragma once
#include <sys/uio.h>
#include <stdint.h>
#include <sys/types.h>
#define MNT_FORCE 0x400000
int nmount(struct iovec *iov, unsigned int niov, int flags);
int unmount(const char *dir, int flags);
/* kqueue API (pulled in by the SDK headers on the real target) */
struct kevent { uintptr_t ident; short filter; unsigned short flags; unsigned int fflags; int64_t data; void *udata; };
#define EVFILT_PROC (-5)
#define EV_ADD 0x1
#define EV_ENABLE 0x4
#define EV_CLEAR 0x20
#define NOTE_EXIT 0x80000000
#define NOTE_FORK 0x40000000
#define NOTE_EXEC 0x20000000
#define NOTE_TRACK 0x00000001
#define NOTE_CHILD 0x00000004
#define EV_SET(kevp, a, b, c, d, e, f) do { struct kevent *_kevp = (kevp); \
    _kevp->ident = (a); _kevp->filter = (b); _kevp->flags = (c); \
    _kevp->fflags = (d); _kevp->data = (e); _kevp->udata = (f); } while (0)
int kqueue(void);
int kevent(int kq, const struct kevent *changelist, int nchanges, struct kevent *eventlist, int nevents, const struct timespec *timeout);
