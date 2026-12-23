# Home Assistant Solix BLE

Home Assistant integration for monitoring and controlling Anker devices using a Bluetooth connection.

## Features

- 🔋 Battery percentage
- ⚡ Total Power In/Out
- 🎛️ AC/DC output control
- 🔌 AC Power In/Out
- 🚗 DC Power In/Out
- ⏰ AC/DC Timer value
- ⏲️ Time remaining to full/empty
- ☀️ Solar Power In
- 💻 USB Port Power
- 📱 USB Port Status & control
- ⚙️ Firmware version
- 🩺 Battery health
- 🌡️ Battery temperature
- ↔️ Expansion batteries (Charge, Temperature, Health, Firmware)
- 💡 Light bar status
- 🖥️ Display status & control
- ✔️ More emojis than strictly necessary


## Supported devices

This lists the supported devices, more information on what features are supported can be found in the underlying libraries [documentation](https://solixble.readthedocs.io/en/latest/index.html).

- C300(X)
- C300(X) DC
- C800(X)
- C1000(X)
- C1000(X) Gen 2
- F2000
- F2600
- F3800
- F3800 Plus
- Anker Prime Charge Base 150w
- Anker Prime 160w Charger
- Anker Prime 250w Charger
- Anker Prime 20k (220w) Power Bank
- Anker Prime MagGo 3-in-1
- Solarbank 2
- Potentially more!

## Installation (HACS)

1. Ensure [HACS](https://custom-components.github.io/hacs/installation/manual/) is installed.
2. Add `https://github.com/flip-dots/HaSolixBLE` as a [custom repository](https://custom-components.github.io/hacs/usage/settings/#add-custom-repositories)
3. Install integration.
4. Restart your instance.

## Setup

1. Ensure the connection light is blinking. This can be achieved by pressing the IoT button or holding it to reset Bluetooth. The device indicator on the screen should be flashing.
2. Go to the devices page in Home Assistant and click `Add` on the device. It should be automatically detected. If not head to SolixBLE and select "Setup up another instance of Solix BLE" to manually scan for devices and select the device in the drop down.
3. Select the correct model for your device in the drop down. If your model is not supported select unknown and follow the steps for adding support for a new device below.
4. Click confirm, the device should be added, this may take a while as a connection is negotiated.
5. Profit???

## Limitations

- It is not possible to use Bluetooth and Wi-Fi at the same time.
- Newer firmware versions require a button push during the first connection, support for which is work in progress but as a workaround it is possible to still connect by rapidly pressing the pairing button during the first connection.


## Adding support for new devices

Support for new devices can be added by setting up this integration with an unsupported device and enabling debug logging, this causes the raw telemetry data and differences between values between updates to be printed to the debug log, this can be used to determine what bytes mean what by turning things on and off and finding what value change corresponds with that in the log. You are welcome to submit a PR to the underlying library [SolixBLE](https://github.com/flip-dots/SolixBLE) to add support or to raise a GitHub issue with all of the indexes of the values and what they correspond to and I am happy to add support myself. See the underlying libraries [docs](https://solixble.readthedocs.io/en/latest/new_devices.html), this [PR](https://github.com/flip-dots/SolixBLE/pull/8), and this [discussion](https://github.com/thomluther/anker-solix-api/discussions/222) for more information on how to go about decoding different properties.


## Disclaimer

Home Assistant Solix BLE is a software library designed to work with Anker Solix/Prime devices. ANKER is a registered trademark of Anker Innovations Limited. This project is not affiliated with, endorsed by, or sponsored by Anker Innovations Limited (Though I wouldn't mind being sponsored 😉). All other trademarks cited herein are the property of their respective owners.
