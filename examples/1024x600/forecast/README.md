# Forecast (1024×600)

The [Forecast](../../480x480/forecast/README.md) on the 1024×600 screen of the STM32H7_CORE: the
same code, whose weather icons and compass take the size of their cards. The weather of now and
the wind are side by side at the top, the five days under them with bigger icons; the pages of the
setup (place, style, night) have their buttons at the top right and the keyboard across the bottom.

Everything else is as in the [480×480 Forecast](../../480x480/forecast/README.md): up to five
places, swiped left and right, its settings in `weather.json` on the SD card, the night that the
Clock follows too. On the STM32H7_CORE V1.3 the network is a Copper and Code Link companion, with
the V13LINK firmware.

Checked in the simulator, and tried by the author on an STM32H7_CORE V1.3 with the Copper and Code
Link companion: it worked (reported on 14 December 2026).

## Weather data

When it runs on a board, Forecast connects to `api.open-meteo.com` for the weather and to
`geocoding-api.open-meteo.com` to search the places; in the simulator it shows demo data and
connects to nothing. The weather data is by [Open-Meteo](https://open-meteo.com/), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which asks for attribution. Their free
API is for non-commercial use only ([terms](https://open-meteo.com/en/terms)): the example is MIT,
but a commercial product made from it needs their paid plan or another source of weather data.
With real data the status line names the source, as in `Upd. 12:00 - Open-Meteo.com`; with the
demo data it does not.

[Weather](../../480x480/weather/README.md) is a smaller example: the app an AI agent built through the MCP server, with fixed
data and no network.
