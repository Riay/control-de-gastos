import { useRegisterSW } from "virtual:pwa-register/react";

const HOUR = 60 * 60 * 1000;

/**
 * Avisa cuando el servidor ya tiene una versión nueva y deja actualizar con un clic.
 * Revisa al volver a la ventana y cada hora; nunca recarga sola (podrías estar capturando algo).
 */
export function UpdatePrompt() {
  const {
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW({
    onRegisteredSW(_url, registration) {
      if (!registration) return;
      const check = () => {
        if (navigator.onLine) void registration.update().catch(() => undefined);
      };
      setInterval(check, HOUR);
      document.addEventListener("visibilitychange", () => {
        if (document.visibilityState === "visible") check();
      });
    },
  });
  if (!needRefresh) return null;
  return (
    <div className="toast" role="status">
      Hay una versión nueva.
      <button className="pri sm" onClick={() => void updateServiceWorker(true)}>
        Actualizar
      </button>
      <button className="ghost sm" onClick={() => setNeedRefresh(false)}>
        Después
      </button>
    </div>
  );
}
