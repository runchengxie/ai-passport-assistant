#pragma once
#include <cstdio>
#include <string>
inline bool ValidLocalEndpoint(const std::string& url) {
    unsigned a, b, c, d, port;
    int used = 0;
    if (std::sscanf(url.c_str(), "ws://%u.%u.%u.%u:%u/xiaozhi/v1/%n", &a, &b, &c, &d, &port,
                    &used) != 5)
        return false;
    if (used == 0 || static_cast<size_t>(used) != url.size() || a > 255 || b > 255 || c > 255 ||
        d > 255 || port == 0 || port > 65535)
        return false;
    return a == 10 || (a == 172 && b >= 16 && b <= 31) || (a == 192 && b == 168);
}
