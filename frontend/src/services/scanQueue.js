const storeName = 'scans'

function openQueue() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('agrin-scan-queue', 1)
    request.onupgradeneeded = () => request.result.createObjectStore(storeName, { keyPath: 'id' })
    request.onsuccess = () => resolve(request.result)
    request.onerror = () => reject(request.error)
  })
}

async function accessQueue(mode, operation) {
  const database = await openQueue()
  try {
    return await new Promise((resolve, reject) => {
      const transaction = database.transaction(storeName, mode)
      const request = operation(transaction.objectStore(storeName))
      transaction.oncomplete = () => resolve(request.result)
      transaction.onabort = () => reject(transaction.error)
      transaction.onerror = () => reject(transaction.error)
    })
  } finally {
    database.close()
  }
}

export const readScanQueue = () => accessQueue('readonly', store => store.getAll())
export const writeScanQueue = entry => accessQueue('readwrite', store => store.put(entry))
export const removeQueuedScan = id => accessQueue('readwrite', store => store.delete(id))
