import deckyPlugin from "@decky/rollup";

const config = deckyPlugin({});
// The distributable intentionally contains only the executable bundle. Keep
// source maps out of the artifact instead of leaving a dangling map reference.
config.output.sourcemap = false;
export default config;
