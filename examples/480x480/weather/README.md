# Weather

The result of the recorded session of [From a prompt to an app](../../../docs/mcp-demo.md): an AI
agent built it through the MCP server from one sentence, and another agent later reworked it, with
weather icons and a new layout. The session is in `mcp-session.json`, what it produced in
`mcp-result.json`, and this `project.json` is the reworked version.

It shows a five-day forecast for three cities and a settings page for Celsius or Fahrenheit. Its
data is fixed, in the `forecast` module: the app connects to nothing, and runs the same in the
simulator and in the tests.

For the complete weather app, with real data, places to search and settings kept on the board, see
[Forecast](../forecast/README.md).
