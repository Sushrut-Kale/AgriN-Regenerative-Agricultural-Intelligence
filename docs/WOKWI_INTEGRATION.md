# Connect the AgriSense Wokwi circuit

The linked project supplies the circuit used in `firmware/wokwi/diagram.json`. The repository build adds authenticated REST ingestion to that circuit. The hosted project remains the upstream monitor sketch until its owner replaces it or creates a private fork. [Wokwi project](https://wokwi.com/projects/481600761380704257)

| Component | ESP32 pin |
| --- | --- |
| Moisture, pH, EC potentiometers | GPIO 34, 35, 32 |
| DS18B20 | GPIO 4 |
| OLED SDA/SCL | GPIO 21/22 |
| Green/red LEDs | GPIO 26/27 |

1. Start FastAPI with `uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload` from the project virtual environment.
2. Open `/devices/register?profile=wokwi`, enter the farm ID, and optionally bind to a field from its workspace. Save the device ID, token, farm ID and field ID privately. Wokwi credentials expire after 24 hours.
3. Copy `firmware/wokwi/agrin_wokwi_config.example.h` to `firmware/wokwi/agrin_wokwi_config.h`. Fill in the values from registration. For local access use `http://host.wokwi.internal:8000` and enable the Wokwi Private IoT Gateway. The simulator's `localhost` refers to the virtual device. [Wokwi networking](https://docs.wokwi.com/guides/esp32-wifi)
4. Build with `uvx platformio run -d firmware/wokwi`. In Wokwi for VS Code, open the folder containing `wokwi.toml` and run the simulation. For a private browser project, use the repository sketch, circuit and `libraries.txt`. Keep the credential header private.
5. In AgriSense Live, enter the device ID and token and select **Connect**. Turn the virtual potentiometers and watch for a new telemetry packet within the 15-second transmit cadence.
6. A deployed HTTPS backend requires its actual origin in `AGRIN_BACKEND_URL` and a trusted root certificate in `AGRIN_ROOT_CA`.

The firmware waits for NTP, sends heartbeats every 30 seconds, retries temporary failures with backoff, and preserves a pending packet across retries. The circuit has no NPK sensor. Unavailable readings are omitted. The local sliders illustrate synthetic scenarios and are independent of the Wokwi circuit.

Use device authentication when verifying persistence:

```sh
curl -H "X-Device-Token: ${AGRIN_DEVICE_TOKEN}" \
  "http://127.0.0.1:8000/api/telemetry/${AGRIN_DEVICE_ID}/latest"
curl -N -H "X-Device-Token: ${AGRIN_DEVICE_TOKEN}" \
  "http://127.0.0.1:8000/api/telemetry/${AGRIN_DEVICE_ID}/stream"
```

PlatformIO built the repository firmware locally. The browser integration suite submits a synthetic device packet to the real API and verifies that the dashboard receives it over SSE. An ESP32 simulation run through the Wokwi Gateway remains to be verified.
