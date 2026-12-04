#include "config_server.h"
#include <esp_http_server.h>
#include <esp_random.h>
#include <cJSON.h>
#include <string>
#include "config_page.h"
#include "endpoint.h"
#include "settings.h"

namespace LocalConfigServer {
static httpd_handle_t server = nullptr;
static std::string nonce;
static bool ValidHost(httpd_req_t* req) {
    char host[64] = {};
    return httpd_req_get_hdr_value_str(req, "Host", host, sizeof(host)) == ESP_OK &&
           std::string(host) == "192.168.4.1:8080";
}
static esp_err_t Page(httpd_req_t* req) {
    if (!ValidHost(req))
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid host");
    httpd_resp_set_type(req, "text/html; charset=utf-8");
    httpd_resp_set_hdr(req, "Cache-Control", "no-store");
    httpd_resp_set_hdr(req, "Content-Security-Policy",
                       "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; "
                       "frame-ancestors 'none'");
    std::string page = kLocalConfigPage;
    const std::string marker = "NONCE_PLACEHOLDER";
    page.replace(page.find(marker), marker.size(), nonce);
    return httpd_resp_send(req, page.c_str(), page.size());
}
static esp_err_t Save(httpd_req_t* req) {
    char origin[64] = {};
    if (!ValidHost(req) ||
        httpd_req_get_hdr_value_str(req, "Origin", origin, sizeof(origin)) != ESP_OK ||
        std::string(origin) != "http://192.168.4.1:8080")
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid origin");
    if (req->content_len <= 0 || req->content_len > 1024)
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid size");
    std::string body(req->content_len, '\0');
    size_t got = 0;
    while (got < body.size()) {
        int n = httpd_req_recv(req, body.data() + got, body.size() - got);
        if (n <= 0)
            return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Incomplete request");
        got += n;
    }
    cJSON* root = cJSON_ParseWithLength(body.data(), body.size());
    if (!root)
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid JSON");
    auto u = cJSON_GetObjectItem(root, "url"), t = cJSON_GetObjectItem(root, "token"),
         n = cJSON_GetObjectItem(root, "nonce");
    bool valid = cJSON_IsString(u) && cJSON_IsString(t) && cJSON_IsString(n) &&
                 nonce == n->valuestring && ValidLocalEndpoint(u->valuestring);
    if (valid) {
        std::string token = t->valuestring;
        valid = token.size() >= 24 && token.size() <= 128 &&
                token.find_first_of(" \r\n\t") == std::string::npos;
    }
    if (valid) {
        Settings s("websocket", true);
        s.SetString("url", u->valuestring);
        s.SetString("token", t->valuestring);
        s.SetInt("version", 1);
    }
    cJSON_Delete(root);
    if (!valid)
        return httpd_resp_send_err(req, HTTPD_400_BAD_REQUEST, "Invalid settings");
    return httpd_resp_sendstr(req, "Saved");
}
void Start() {
    if (server)
        return;
    char value[33];
    snprintf(value, sizeof(value), "%08lx%08lx%08lx%08lx", static_cast<unsigned long>(esp_random()),
             static_cast<unsigned long>(esp_random()), static_cast<unsigned long>(esp_random()),
             static_cast<unsigned long>(esp_random()));
    nonce = value;
    httpd_config_t cfg = HTTPD_DEFAULT_CONFIG();
    cfg.server_port = 8080;
    cfg.ctrl_port = 32769;
    cfg.max_open_sockets = 2;
    cfg.stack_size = 6144;
    cfg.recv_wait_timeout = 5;
    if (httpd_start(&server, &cfg) != ESP_OK) {
        server = nullptr;
        return;
    }
    httpd_uri_t page = {};
    page.uri = "/";
    page.method = HTTP_GET;
    page.handler = Page;
    httpd_uri_t save = {};
    save.uri = "/save";
    save.method = HTTP_POST;
    save.handler = Save;
    httpd_register_uri_handler(server, &page);
    httpd_register_uri_handler(server, &save);
}
void Stop() {
    if (server) {
        httpd_stop(server);
        server = nullptr;
    }
    nonce.clear();
}
}  // namespace LocalConfigServer
