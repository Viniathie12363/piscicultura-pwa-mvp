const DB_NAME = "piscicultura_mvp_db";
const DB_VERSION = 1;
const STORE_FILA = "fila_manejo";
const STORE_LOTES = "cache_lotes";

function openDb() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = (event) => {
      const db = event.target.result;
      if (!db.objectStoreNames.contains(STORE_FILA)) {
        db.createObjectStore(STORE_FILA, { keyPath: "cliente_uuid" });
      }
      if (!db.objectStoreNames.contains(STORE_LOTES)) {
        db.createObjectStore(STORE_LOTES, { keyPath: "id" });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
}

export async function enfileirarManejoOffline(item) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_FILA, "readwrite");
    tx.objectStore(STORE_FILA).put(item);
    tx.oncomplete = () => resolve(item);
    tx.onerror = () => reject(tx.error);
  });
}

export async function listarFilaOffline() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_FILA, "readonly");
    const req = tx.objectStore(STORE_FILA).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}

export async function removerItensFila(uuids) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_FILA, "readwrite");
    const store = tx.objectStore(STORE_FILA);
    uuids.forEach((uuid) => store.delete(uuid));
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function salvarCacheLotes(lotes) {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_LOTES, "readwrite");
    const store = tx.objectStore(STORE_LOTES);
    store.clear();
    lotes.forEach((lote) => store.put(lote));
    tx.oncomplete = () => resolve();
    tx.onerror = () => reject(tx.error);
  });
}

export async function obterCacheLotes() {
  const db = await openDb();
  return new Promise((resolve, reject) => {
    const tx = db.transaction(STORE_LOTES, "readonly");
    const req = tx.objectStore(STORE_LOTES).getAll();
    req.onsuccess = () => resolve(req.result || []);
    req.onerror = () => reject(req.error);
  });
}
