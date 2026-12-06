#ifndef _WEBSOCKET_PROTOCOL_H_
#define _WEBSOCKET_PROTOCOL_H_

#include <atomic>
#include "protocol.h"

#include <freertos/FreeRTOS.h>
#include <freertos/event_groups.h>
#if CONFIG_LOCAL_USB_TRANSPORT
#include "local_terminal/usb_serial_link.h"
#else
#include <web_socket.h>
#endif

#define WEBSOCKET_PROTOCOL_SERVER_HELLO_EVENT (1 << 0)

class WebsocketProtocol : public Protocol {
public:
    WebsocketProtocol();
    ~WebsocketProtocol();

    bool SupportsTurnIds() const override { return turn_ids_.load(); }
    bool SupportsEndpointing() const override { return endpointing_.load(); }
    bool Start() override;
    bool SendAudio(std::unique_ptr<AudioStreamPacket> packet) override;
    bool OpenAudioChannel() override;
    void CloseAudioChannel(bool send_goodbye = true) override;
    bool IsAudioChannelOpened() const override;

private:
    EventGroupHandle_t event_group_handle_;
#if CONFIG_LOCAL_USB_TRANSPORT
    std::unique_ptr<UsbSerialLink> websocket_;
#else
    std::unique_ptr<WebSocket> websocket_;
#endif
    int version_ = 1;
    std::atomic<bool> hello_valid_{false};
    std::atomic<bool> turn_ids_{false}, endpointing_{false};

    void ParseServerHello(const cJSON* root);
    bool SendText(const std::string& text) override;
    std::string GetHelloMessage();
};

#endif
