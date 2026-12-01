# Panda Status for Home Assistant

<p align="center">
  <img src="https://i.imgur.com/bo7pxoH.png" alt="Panda Status" width="960">
</p>

<p align="center">
  <a href="https://www.home-assistant.io/"><img src="https://img.shields.io/badge/Home%20Assistant-2026.11.0%2B-18BCF2?style=for-the-badge&amp;logo=homeassistant&amp;logoColor=white" alt="Home Assistant 2026.11.0 or newer"></a>
  <a href="https://hacs.xyz/"><img src="https://img.shields.io/badge/HACS-Custom-orange?style=for-the-badge&amp;logo=homeassistantcommunitystore&amp;logoColor=white" alt="HACS custom integration"></a>
  <a href="./LICENSE"><img src="https://img.shields.io/github/license/ping-localhost/panda-status?style=for-the-badge" alt="MIT License"></a>
  <a href="https://github.com/ping-localhost/panda-status/stargazers"><img src="https://img.shields.io/github/stars/ping-localhost/panda-status?style=for-the-badge" alt="GitHub stars"></a>
  <a href="https://github.com/ping-localhost/panda-status/issues"><img src="https://img.shields.io/github/issues/ping-localhost/panda-status?style=for-the-badge" alt="Open GitHub issues"></a>
</p>

Monitor and control your BigTreeTech Panda Status display from Home Assistant.

> This is an independent community integration and is not affiliated with or
> endorsed by BigTreeTech.

## Features

- Monitor the Panda Status Wi-Fi access point and network connection.
- See the connected printer name, IP address, serial number, and state.
- Display the Panda Status firmware and device hostname.
- Enable or disable the Wi-Fi access point.
- Control the RGB idle light's power and brightness.
- Switch the light effect mode between supported modes.
- Configure or reconfigure the device entirely from the Home Assistant UI.

## Install

<!-- ha-marketplace:exclude-start -->
1. In Home Assistant, open **Settings → Marketplace** and search for **Panda Status**.
2. If it is not listed, choose **Add from link** and enter
   `ping-localhost/panda-status`, then install the repository.
3. Go to **Settings → Devices & services → Add integration**, search for
   **Panda Status**, and enter the WebSocket URL.
<!-- ha-marketplace:exclude-end -->

See the [Home Assistant Marketplace documentation][marketplace] for details.

## Configure

The integration requires no YAML configuration or Panda Status account.

1. Open **Settings → Devices & services**.
2. Select **Add integration** and search for **Panda Status**.
3. Enter a WebSocket URL such as `ws://192.168.0.33/ws`.
4. Optionally enter a custom device name.

Existing entries can be updated with **Reconfigure** or **Configure**.

## Entities

Panda Status creates sensors for device network, printer, firmware, and connection
details. It also provides a switch for the Wi-Fi access point, a brightness-capable
light for the RGB idle light, and a select entity for the light effect mode. The
previous RGB idle-light switch is retained for existing installations and disabled
by default for new ones.

## Development

Install the development dependencies and run the test suite:

```sh
uv sync
uv run pytest -q tests
```

## License

Distributed under the [MIT License](./LICENSE).

[marketplace]: https://www.home-assistant.io/integrations/marketplace/
