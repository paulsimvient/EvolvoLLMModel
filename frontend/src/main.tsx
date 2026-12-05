import { createRoot } from "react-dom/client";
import App from "./App";
import "./styles.css";

// StrictMode disabled: MapLibre map lifecycle does not tolerate double-mount in this shell.
createRoot(document.getElementById("root")!).render(<App />);
