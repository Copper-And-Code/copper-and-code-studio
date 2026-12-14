# Forecast

A weather station for the ESP32-4848S040 (480×480; the same app for the 1024×600 of the
STM32H7_CORE is in [examples/1024x600/forecast](../../1024x600/forecast/README.md)): the weather of now and of five days from
[Open-Meteo](https://open-meteo.com/), for up to five places, swiped left and right. It keeps its
settings in `weather.json` in the folder of the home: the flash of this board, dims the backlight at night and speaks English or
Italian, the language chosen on the Display page of Settings.

The WiFi networks are those of the [Settings](../settings/README.md) app, in
`cac_settings.json`: Forecast connects with `cac_settings.connect()`, a module of the project.
Without a saved network in range it says so in its status line. A `weather.json` of the earlier
version, which kept one network of its own, gives it to `cac_settings.json` on the first start.

**SET** opens the setup in three steps: places, style (theme, units, refresh, brightness)
and night.

In the simulator there is no WiFi: the places found and the weather are demo data, so every page
can be tried. Open `project.json` and press F5. It is the English version of
an example the author made in Italian.

On the ESP32-4848S040 it can be started from the board's home menu, and it is the app of power-on
until another is chosen on the Start page of Settings: see [the home menu of the board](../settings/README.md#the-home-menu-of-the-board).

Tried by the author on the ESP32-4848S040: it worked (reported on 14 December 2026).

## Weather data

When it runs on a board, Forecast connects to `api.open-meteo.com` for the weather and to
`geocoding-api.open-meteo.com` to search the places; in the simulator it shows demo data and
connects to nothing. The weather data is by [Open-Meteo](https://open-meteo.com/), under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), which asks for attribution. Their free
API is for non-commercial use only ([terms](https://open-meteo.com/en/terms)): the example is MIT,
but a commercial product made from it needs their paid plan or another source of weather data.
With real data the status line names the source, as in `Upd. 12:00 - Open-Meteo.com`; with the
demo data it does not.

[Weather](../weather/README.md) is a smaller example: the app an AI agent built through the MCP server, with fixed
data and no network.
