/* second_ip.c: test only. Loaded into the second test client (LD_PRELOAD), it makes its UDP packets leave from 127.0.0.2,
   so a local server with test_identity=1 can tell two clients of one account apart. Changes only packets sent to 127.x.x.x. */
#define _GNU_SOURCE
#include <arpa/inet.h>
#include <dlfcn.h>
#include <netinet/in.h>
#include <string.h>
#include <sys/socket.h>

static int local_udp(int fd, const struct sockaddr *to) {
    int type = 0; socklen_t n = sizeof type;
    const struct sockaddr_in *in = (const void *)to;
    return to && to->sa_family == AF_INET && (ntohl(in->sin_addr.s_addr) >> 24) == 127
        && !getsockopt(fd, SOL_SOCKET, SO_TYPE, &type, &n) && type == SOCK_DGRAM;
}

ssize_t sendmsg(int fd, const struct msghdr *msg, int flags) {
    static ssize_t (*real)(int, const struct msghdr *, int);
    if (!real) real = dlsym(RTLD_NEXT, "sendmsg");
    if (msg->msg_controllen || !local_udp(fd, msg->msg_name)) return real(fd, msg, flags);
    union { struct cmsghdr align; char buf[CMSG_SPACE(sizeof(struct in_pktinfo))]; } control;
    memset(&control, 0, sizeof control);
    struct msghdr m = *msg;
    m.msg_control = control.buf; m.msg_controllen = sizeof control.buf;
    struct cmsghdr *c = CMSG_FIRSTHDR(&m);
    c->cmsg_level = IPPROTO_IP; c->cmsg_type = IP_PKTINFO; c->cmsg_len = CMSG_LEN(sizeof(struct in_pktinfo));
    struct in_pktinfo info = {0};
    info.ipi_spec_dst.s_addr = htonl(0x7f000002);
    memcpy(CMSG_DATA(c), &info, sizeof info);
    return real(fd, &m, flags);
}

ssize_t sendto(int fd, const void *data, size_t size, int flags, const struct sockaddr *to, socklen_t len) {
    struct iovec v = {(void *)data, size};
    struct msghdr m = {.msg_name = (void *)to, .msg_namelen = len, .msg_iov = &v, .msg_iovlen = 1};
    return sendmsg(fd, &m, flags);
}
