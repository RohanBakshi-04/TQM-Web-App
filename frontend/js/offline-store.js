/**
 * HMS Progressive Web App (PWA) Offline Storage & Sync Engine
 * Module 4.38 / Phase 53 of 60
 * 
 * Provides client-side IndexedDB persistence, offline operation queues,
 * draft form management, conflict resolution storage, and automated synchronization.
 */

(function () {
    const DB_NAME = 'hms_offline_db';
    const DB_VERSION = 1;

    let dbPromise = null;

    // Allowed offline write operation types
    const PERMITTED_OFFLINE_OPERATIONS = new Set([
        'ATTENDANCE_RECORD',
        'MAINTENANCE_WORK_NOTE',
        'MAINTENANCE_INSPECTION_CHECKLIST',
        'STUDENT_OUTPASS_DRAFT',
        'COMPLAINT_DRAFT',
        'SECURITY_INCIDENT_DRAFT'
    ]);

    function openDatabase() {
        if (!dbPromise) {
            dbPromise = new Promise((resolve, reject) => {
                if (!window.indexedDB) {
                    console.warn('[OfflineStore] IndexedDB not supported by this browser environment.');
                    resolve(null);
                    return;
                }

                const request = window.indexedDB.open(DB_NAME, DB_VERSION);

                request.onupgradeneeded = (event) => {
                    const db = event.target.result;

                    // 1. Cached Reference Tables (Rooms, directory, duty rosters)
                    if (!db.objectStoreNames.contains('cached_references')) {
                        db.createObjectStore('cached_references', { keyPath: 'key' });
                    }

                    // 2. Offline Mutation Queue
                    if (!db.objectStoreNames.contains('offline_queue')) {
                        const queueStore = db.createObjectStore('offline_queue', { keyPath: 'operation_id' });
                        queueStore.createIndex('status', 'status', { unique: false });
                        queueStore.createIndex('created_at', 'created_at', { unique: false });
                    }

                    // 3. Offline Form Drafts
                    if (!db.objectStoreNames.contains('offline_drafts')) {
                        const draftStore = db.createObjectStore('offline_drafts', { keyPath: 'draft_id' });
                        draftStore.createIndex('form_type', 'form_type', { unique: false });
                    }

                    // 4. Synchronization Conflicts
                    if (!db.objectStoreNames.contains('sync_conflicts')) {
                        const conflictStore = db.createObjectStore('sync_conflicts', { keyPath: 'conflict_id' });
                        conflictStore.createIndex('resolution_status', 'resolution_status', { unique: false });
                    }
                };

                request.onsuccess = (event) => resolve(event.target.result);
                request.onerror = (event) => {
                    console.error('[OfflineStore] IndexedDB open error:', event.target.error);
                    reject(event.target.error);
                };
            });
        }
        return dbPromise;
    }

    const HMSOfflineStore = {
        isOnline: navigator.onLine,

        // ---------------------------------------------------------------------
        // 1. Initialization & Network State Listeners
        // ---------------------------------------------------------------------
        async init() {
            await openDatabase();
            this.bindNetworkListeners();
            this.notifyState();
            console.log('[OfflineStore] Initialized. Network status:', this.isOnline ? 'ONLINE' : 'OFFLINE');
        },

        bindNetworkListeners() {
            window.addEventListener('online', () => {
                this.isOnline = true;
                this.notifyState();
                console.log('[OfflineStore] Connection restored. Triggering automatic sync.');
                this.syncQueue();
            });

            window.addEventListener('offline', () => {
                this.isOnline = false;
                this.notifyState();
                console.log('[OfflineStore] Device entered offline mode.');
            });
        },

        notifyState() {
            window.dispatchEvent(new CustomEvent('hms:network-status-changed', {
                detail: { isOnline: this.isOnline }
            }));
            this.refreshPendingBadge();
        },

        // ---------------------------------------------------------------------
        // 2. Offline Operation Queue Management
        // ---------------------------------------------------------------------
        async enqueueOperation(operationType, payload, entityType = null, entityId = null) {
            if (!PERMITTED_OFFLINE_OPERATIONS.has(operationType)) {
                throw new Error(`Operation type '${operationType}' is not permitted for offline capture.`);
            }

            const db = await openDatabase();
            if (!db) throw new Error('Offline storage unavailable.');

            const operationId = 'op_' + Date.now() + '_' + Math.random().toString(36).substring(2, 9);
            const idempotencyKey = 'idem_' + operationId;
            const nowIso = new Date().toISOString();

            const record = {
                operation_id: operationId,
                operation_type: operationType,
                entity_type: entityType,
                entity_id: entityId,
                payload: payload,
                idempotency_key: idempotencyKey,
                created_at: nowIso,
                status: 'Pending',
                retry_count: 0,
                error_message: null
            };

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_queue', 'readwrite');
                const store = tx.objectStore('offline_queue');
                const req = store.put(record);
                req.onsuccess = () => {
                    console.log(`[OfflineStore] Queued offline operation: ${operationType} (${operationId})`);
                    this.refreshPendingBadge();
                    resolve(record);
                };
                req.onerror = () => reject(req.error);
            });
        },

        async getPendingOperations() {
            const db = await openDatabase();
            if (!db) return [];

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_queue', 'readonly');
                const store = tx.objectStore('offline_queue');
                const req = store.getAll();
                req.onsuccess = () => {
                    const pending = req.result.filter(r => r.status === 'Pending' || r.status === 'Failed');
                    resolve(pending);
                };
                req.onerror = () => reject(req.error);
            });
        },

        async updateOperationStatus(operationId, status, errorMessage = null) {
            const db = await openDatabase();
            if (!db) return;

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_queue', 'readwrite');
                const store = tx.objectStore('offline_queue');
                const req = store.get(operationId);
                req.onsuccess = () => {
                    const record = req.result;
                    if (record) {
                        record.status = status;
                        if (errorMessage) record.error_message = errorMessage;
                        if (status === 'Failed') record.retry_count = (record.retry_count || 0) + 1;
                        store.put(record);
                    }
                    resolve();
                };
                req.onerror = () => reject(req.error);
            });
        },

        async removeOperation(operationId) {
            const db = await openDatabase();
            if (!db) return;

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_queue', 'readwrite');
                const store = tx.objectStore('offline_queue');
                const req = store.delete(operationId);
                req.onsuccess = () => {
                    this.refreshPendingBadge();
                    resolve();
                };
                req.onerror = () => reject(req.error);
            });
        },

        // ---------------------------------------------------------------------
        // 3. Cached Reference Store (Read-Only Offline Data)
        // ---------------------------------------------------------------------
        async saveReference(key, data, ttlMinutes = 1440) {
            const db = await openDatabase();
            if (!db) return;

            const record = {
                key: key,
                data: data,
                expires_at: Date.now() + (ttlMinutes * 60 * 1000),
                cached_at: new Date().toISOString()
            };

            return new Promise((resolve, reject) => {
                const tx = db.transaction('cached_references', 'readwrite');
                const store = tx.objectStore('cached_references');
                const req = store.put(record);
                req.onsuccess = () => resolve();
                req.onerror = () => reject(req.error);
            });
        },

        async getReference(key) {
            const db = await openDatabase();
            if (!db) return null;

            return new Promise((resolve, reject) => {
                const tx = db.transaction('cached_references', 'readonly');
                const store = tx.objectStore('cached_references');
                const req = store.get(key);
                req.onsuccess = () => {
                    const record = req.result;
                    if (!record) {
                        resolve(null);
                        return;
                    }
                    if (record.expires_at && Date.now() > record.expires_at) {
                        console.log(`[OfflineStore] Cached reference '${key}' expired.`);
                        resolve(null);
                        return;
                    }
                    resolve(record.data);
                };
                req.onerror = () => reject(req.error);
            });
        },

        // ---------------------------------------------------------------------
        // 4. Offline Drafts Store
        // ---------------------------------------------------------------------
        async saveDraft(formType, data, draftId = null) {
            const db = await openDatabase();
            if (!db) return null;

            const id = draftId || 'draft_' + Date.now();
            const record = {
                draft_id: id,
                form_type: formType,
                data: data,
                updated_at: new Date().toISOString()
            };

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_drafts', 'readwrite');
                const store = tx.objectStore('offline_drafts');
                const req = store.put(record);
                req.onsuccess = () => resolve(record);
                req.onerror = () => reject(req.error);
            });
        },

        async getDrafts(formType = null) {
            const db = await openDatabase();
            if (!db) return [];

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_drafts', 'readonly');
                const store = tx.objectStore('offline_drafts');
                const req = store.getAll();
                req.onsuccess = () => {
                    const drafts = formType ? req.result.filter(d => d.form_type === formType) : req.result;
                    resolve(drafts);
                };
                req.onerror = () => reject(req.error);
            });
        },

        async deleteDraft(draftId) {
            const db = await openDatabase();
            if (!db) return;

            return new Promise((resolve, reject) => {
                const tx = db.transaction('offline_drafts', 'readwrite');
                const store = tx.objectStore('offline_drafts');
                const req = store.delete(draftId);
                req.onsuccess = () => resolve();
                req.onerror = () => reject(req.error);
            });
        },

        // ---------------------------------------------------------------------
        // 5. Synchronization Engine
        // ---------------------------------------------------------------------
        async syncQueue() {
            if (!navigator.onLine) {
                console.log('[OfflineStore] Cannot sync: Device is offline.');
                return { success: false, reason: 'Device is offline' };
            }

            const pending = await this.getPendingOperations();
            if (pending.length === 0) {
                console.log('[OfflineStore] No pending offline operations to sync.');
                return { success: true, count: 0 };
            }

            console.log(`[OfflineStore] Starting sync for ${pending.length} pending operations...`);
            window.dispatchEvent(new CustomEvent('hms:sync-status-changed', {
                detail: { status: 'SYNCING', count: pending.length }
            }));

            // Prepare batch payload
            const batchPayload = {
                batch_id: 'batch_' + Date.now(),
                client_sync_started_at: new Date().toISOString(),
                operations: pending.map(op => ({
                    operation_id: op.operation_id,
                    operation_type: op.operation_type,
                    entity_type: op.entity_type,
                    entity_id: op.entity_id,
                    payload: op.payload,
                    idempotency_key: op.idempotency_key,
                    client_timestamp: op.created_at
                }))
            };

            try {
                // Post to backend sync endpoint
                const response = await fetch('/api/v1/pwa/sync', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'Authorization': window.API ? window.API.getAuthHeader() : ''
                    },
                    body: JSON.stringify(batchPayload)
                });

                const result = await response.json();

                if (!response.ok) {
                    throw new Error(result.detail || 'Sync server error');
                }

                console.log('[OfflineStore] Sync response:', result);

                // Process item results
                const opResults = result.data ? result.data.results : [];
                for (const opRes of opResults) {
                    if (opRes.status === 'APPLIED') {
                        await this.removeOperation(opRes.operation_id);
                    } else if (opRes.status === 'CONFLICT') {
                        await this.updateOperationStatus(opRes.operation_id, 'Conflict', opRes.error || 'Server conflict detected');
                        // Record conflict locally
                        await this.recordConflict({
                            conflict_id: 'conf_' + opRes.operation_id,
                            operation_id: opRes.operation_id,
                            entity_type: opRes.entity_type,
                            entity_id: opRes.entity_id,
                            server_state: opRes.server_state,
                            conflict_reason: opRes.conflict_reason || 'Timestamp mismatch',
                            created_at: new Date().toISOString()
                        });
                    } else {
                        await this.updateOperationStatus(opRes.operation_id, 'Failed', opRes.error || 'Unknown server rejection');
                    }
                }

                this.refreshPendingBadge();
                window.dispatchEvent(new CustomEvent('hms:sync-status-changed', {
                    detail: { status: 'COMPLETED', result: result.data }
                }));

                return { success: true, count: opResults.length, result: result.data };

            } catch (err) {
                console.error('[OfflineStore] Sync failed:', err);
                window.dispatchEvent(new CustomEvent('hms:sync-status-changed', {
                    detail: { status: 'FAILED', error: err.message }
                }));
                return { success: false, error: err.message };
            }
        },

        async recordConflict(conflict) {
            const db = await openDatabase();
            if (!db) return;

            return new Promise((resolve, reject) => {
                const tx = db.transaction('sync_conflicts', 'readwrite');
                const store = tx.objectStore('sync_conflicts');
                conflict.resolution_status = 'PENDING_REVIEW';
                const req = store.put(conflict);
                req.onsuccess = () => resolve();
                req.onerror = () => reject(req.error);
            });
        },

        async getConflicts() {
            const db = await openDatabase();
            if (!db) return [];

            return new Promise((resolve, reject) => {
                const tx = db.transaction('sync_conflicts', 'readonly');
                const store = tx.objectStore('sync_conflicts');
                const req = store.getAll();
                req.onsuccess = () => resolve(req.result);
                req.onerror = () => reject(req.error);
            });
        },

        async refreshPendingBadge() {
            try {
                const pending = await this.getPendingOperations();
                const badgeEl = document.getElementById('pwa-pending-sync-badge');
                if (badgeEl) {
                    if (pending.length > 0) {
                        badgeEl.textContent = `${pending.length} Pending`;
                        badgeEl.classList.remove('hidden');
                    } else {
                        badgeEl.classList.add('hidden');
                    }
                }
            } catch (e) {
                // Ignore DOM errors
            }
        },

        async clearUserData() {
            const db = await openDatabase();
            if (!db) return;

            const tx = db.transaction(['offline_queue', 'offline_drafts', 'sync_conflicts'], 'readwrite');
            tx.objectStore('offline_queue').clear();
            tx.objectStore('offline_drafts').clear();
            tx.objectStore('sync_conflicts').clear();
            this.refreshPendingBadge();
            console.log('[OfflineStore] Cleared user offline data on logout.');
        }
    };

    // Attach to global window
    window.HMSOfflineStore = HMSOfflineStore;

    // Auto-initialize when DOM is ready
    if (document.readyState === 'loading') {
        document.addEventListener('DOMContentLoaded', () => HMSOfflineStore.init());
    } else {
        HMSOfflineStore.init();
    }
})();
