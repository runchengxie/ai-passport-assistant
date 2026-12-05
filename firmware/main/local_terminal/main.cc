#include <esp_err.h>
#include <esp_log.h>
#include <nvs_flash.h>
#include "application.h"
#if CONFIG_LOCAL_PERFORMANCE_MONITOR
#include "performance_monitor.h"
#endif

extern "C" void app_main() {
    const auto result = nvs_flash_init();
    if (result != ESP_OK)
        ESP_LOGE("PassportMain", "NVS initialization failed; preserving stored configuration");
    ESP_ERROR_CHECK(result);  // Never erase NVS as an automatic recovery action.
    auto& app = Application::GetInstance();
    app.Initialize();
#if CONFIG_LOCAL_PERFORMANCE_MONITOR
    StartLocalPerformanceMonitor();
#endif
    app.Run();
}
