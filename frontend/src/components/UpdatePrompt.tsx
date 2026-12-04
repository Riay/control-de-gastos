import { useRegisterSW } from "virtual:pwa-register/react";

/** Avisa cuando hay una versión nueva desplegada y deja actualizar con un clic. */
export function UpdatePrompt() {
  const {
    needRefresh: [needRefresh, setNeedRefresh],
    updateServiceWorker,
  } = useRegisterSW();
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
