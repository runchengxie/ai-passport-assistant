#pragma once
#include <functional>
#include <memory>
#include <string>

class UsbSerialLink {
public:
    using DataCallback = std::function<void(const char*, size_t, bool)>;
    ~UsbSerialLink();
    void OnData(DataCallback callback) { data_ = std::move(callback); }
    void OnDisconnected(std::function<void()> callback) { closed_ = std::move(callback); }
    bool Connect();
    bool IsConnected() const;
    bool Send(const void* data, size_t size, bool binary = false);
    bool Send(const std::string& text) { return Send(text.data(), text.size()); }

private:
    struct State;
    std::shared_ptr<State> state_;
    DataCallback data_;
    std::function<void()> closed_;
    static void Worker(void* arg);
};
