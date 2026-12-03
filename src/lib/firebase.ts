import { initializeApp, getApps, getApp } from 'firebase/app';
import { STORAGE_KEYS, getLocalData, setLocalData } from './storage';
import {
  getStorage,
  ref,
  uploadBytes,
  getDownloadURL
} from 'firebase/storage';
import {
  getAuth,
  createUserWithEmailAndPassword,
  signInWithEmailAndPassword,
  signOut,
  onAuthStateChanged,
  updatePassword,
  User as FirebaseUser,
} from 'firebase/auth';
import { getFunctions, httpsCallable } from 'firebase/functions';
import {
  getFirestore,
  collection,
  doc,
  getDoc,
  getDocs,
  setDoc,
  updateDoc,
  deleteDoc,
  query,
  where,
  orderBy,
  addDoc,
  serverTimestamp,
  Firestore,
} from 'firebase/firestore';

// Firebase project config
const firebaseConfig = {
  apiKey: "AIzaSyBbOn7aAiASAIeNRoFbQ36229VSsQIeDVQ",
  authDomain: "garage-manager-dz.firebaseapp.com",
  projectId: "garage-manager-dz",
  storageBucket: "garage-manager-dz.firebasestorage.app",
  messagingSenderId: "893559187087",
  appId: "1:893559187087:web:562239ff80f151b7afb2fa"
};

const app = !getApps().length ? initializeApp(firebaseConfig) : getApp();
export const auth = getAuth(app);
export const cloudFunctions = getFunctions(app);

const FIRESTORE_DATABASE_ID = "(default)";

export const db: Firestore = (() => {
  try {
    return getFirestore(app, FIRESTORE_DATABASE_ID);
  } catch (e) {
    console.warn('[Firebase] Initializing Firestore with default database:', e);
    return getFirestore(app);
  }
})();

export const storage = getStorage(app);

export type SubscriptionPlan = 'Demo' | 'Monthly' | '3 Months' | '6 Months' | '12 Months' | 'Standard' | string;
export type StoreStatus = 'active' | 'suspended' | 'expired';

export interface SaaSStore {
  id: string;
  ownerId: string;
  storeName: string;
  companyName: string;
  ownerName: string;
  phone: string;
  email: string;
  passwordHash?: string;
  role?: 'admin' | 'employee' | 'vendeur';
  status: StoreStatus;
  plan: SubscriptionPlan;
  subscriptionStartDate: string;
  subscriptionEndDate: string;
  expiryDate: string;
  createdAt: string;
  paymentMethod?: string;
  paymentReceiptUrl?: string;
  paymentStatus?: string;
  isTrial?: boolean;
}

export interface AuditLogItem {
  id?: string;
  storeId: string;
  date: string;
  time: string;
  user: string;
  ip: string;
  action: string;
}

export async function hashPasswordSecurely(password: string): Promise<string> {
  const msgBuffer = new TextEncoder().encode(password + "_dz_salt_2026");
  const hashBuffer = await crypto.subtle.digest("SHA-256", msgBuffer);
  const hashArray = Array.from(new Uint8Array(hashBuffer));
  return hashArray.map((b) => b.toString(16).padStart(2, "0")).join("");
}

export function getStoreExpiryDate(target?: SaaSStore | null): string {
  if (!target) return '';
  return target.expiryDate || target.subscriptionEndDate || '';
}

export function getDaysRemaining(targetInput?: string | SaaSStore | null): number {
  if (!targetInput) return 0;
  let dateStr = '';
  if (typeof targetInput === 'string') {
    dateStr = targetInput;
  } else {
    dateStr = getStoreExpiryDate(targetInput);
  }
  if (!dateStr) return 0;

  const end = new Date(dateStr);
  if (isNaN(end.getTime())) return 0;

  const now = new Date();
  const diffMs = end.getTime() - now.getTime();
  if (diffMs <= 0) return 0;
  return Math.ceil(diffMs / (1000 * 60 * 60 * 24));
}

export interface SubscriptionBadgeInfo {
  daysRemaining: number;
  label: string;
  badgeClass: string;
  isExpired: boolean;
  showAlert: boolean;
  alertLevel: 'none' | '30' | '15' | '7' | '3' | 'last' | 'expired';
}

export function getSubscriptionBadgeInfo(store?: SaaSStore | null): SubscriptionBadgeInfo {
  if (!store) {
    return {
      daysRemaining: 0,
      label: 'Abonnement inconnu',
      badgeClass: 'bg-slate-800 text-slate-400',
      isExpired: true,
      showAlert: false,
      alertLevel: 'expired',
    };
  }

  const expiry = store.expiryDate || store.subscriptionEndDate;
  const days = getDaysRemaining(expiry);

  if (store.status === 'expired' || store.status === 'suspended' || days <= 0) {
    return {
      daysRemaining: 0,
      label: 'Expiré (0 jour)',
      badgeClass: 'bg-red-600/30 text-red-400 border border-red-500/50 font-bold animate-pulse',
      isExpired: true,
      showAlert: true,
      alertLevel: 'expired',
    };
  }

  if (days === 1) {
    return {
      daysRemaining: 1,
      label: 'Dernier jour !',
      badgeClass: 'bg-red-600 text-white border border-red-400 font-extrabold animate-pulse',
      isExpired: false,
      showAlert: true,
      alertLevel: 'last',
    };
  }

  if (days <= 3) {
    return {
      daysRemaining: days,
      label: `${days} jours restants`,
      badgeClass: 'bg-red-500/25 text-red-400 border border-red-500 font-bold',
      isExpired: false,
      showAlert: true,
      alertLevel: '3',
    };
  }

  if (days <= 7) {
    return {
      daysRemaining: days,
      label: `${days} jours restants`,
      badgeClass: 'bg-orange-500/25 text-orange-400 border border-orange-500/50 font-bold',
      isExpired: false,
      showAlert: true,
      alertLevel: '7',
    };
  }

  if (days <= 15) {
    return {
      daysRemaining: days,
      label: `${days} jours restants`,
      badgeClass: 'bg-yellow-500/25 text-yellow-300 border border-yellow-500/40',
      isExpired: false,
      showAlert: true,
      alertLevel: '15',
    };
  }

  return {
    daysRemaining: days,
    label: `${days} jours restants`,
    badgeClass: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/40',
    isExpired: false,
    showAlert: false,
    alertLevel: 'none',
  };
}

export async function uploadBaridiMobReceipt(file: File, emailOrStore: string): Promise<string> {
  const cleanKey = emailOrStore.replace(/[^a-zA-Z0-9]/g, '_');
  const timestamp = Date.now();
  const fileExt = file.name.split('.').pop() || 'png';
  const storageRef = ref(storage, `receipts/baridimob_${cleanKey}_${timestamp}.${fileExt}`);
  const snapshot = await uploadBytes(storageRef, file);
  return await getDownloadURL(snapshot.ref);
}

export function getLocalStores(): SaaSStore[] {
  try {
    const raw = localStorage.getItem('gm_dz_saas_stores');
    if (!raw) return [];
    return JSON.parse(raw);
  } catch {
    return [];
  }
}

function saveLocalStoresCache(stores: SaaSStore[]): void {
  try {
    localStorage.setItem('gm_dz_saas_stores', JSON.stringify(stores));
  } catch {
    // ignore
  }
}

export async function ensureSuperAdminAndDemoStore(): Promise<void> {
  // Security hardened: User credentials and initialization are managed via server-side Admin SDK
  return;
}

export async function signUpSaaSStore(data: {
  email: string;
  storeName: string;
  companyName: string;
  ownerName: string;
  phone: string;
  plan?: SubscriptionPlan;
  ownerId?: string;
  paymentMethod?: string;
  paymentReceiptUrl?: string;
  paymentStatus?: string;
}) {
  const cleanEmail = data.email.toLowerCase().trim();
  const targetId = data.ownerId || ('store-' + Math.random().toString(36).substring(2, 10));

  // The store is provisioned by the backend: trial dates, status and role are decided server-side,
  // so the client can no longer grant itself a subscription (see createStoreAccount in functions/index.js).
  const createStoreFn = httpsCallable<
    {
      ownerId?: string;
      ownerName: string;
      email: string;
      phone: string;
      companyName: string;
      storeName: string;
      plan: string;
      paymentMethod?: string;
      paymentReceiptUrl?: string;
    },
    { success: boolean; storeId: string }
  >(cloudFunctions, 'createStoreAccount');

  let storeId = targetId;
  try {
    const result = await createStoreFn({
      ...(data.ownerId ? { ownerId: data.ownerId } : {}),
      ownerName: data.ownerName || 'Gérant Principal',
      email: cleanEmail,
      phone: data.phone || '0550 00 00 00',
      companyName: data.companyName || data.storeName || 'Garage Manager DZ',
      storeName: data.storeName || data.companyName || 'Garage Manager DZ',
      plan: data.plan && data.plan !== 'Demo' ? data.plan : 'Standard',
      ...(data.paymentMethod ? { paymentMethod: data.paymentMethod } : {}),
      ...(data.paymentReceiptUrl ? { paymentReceiptUrl: data.paymentReceiptUrl } : {}),
    });
    storeId = result.data.storeId || targetId;
    await logAuditAction({
      storeId,
      action: 'Registration - Création boutique SaaS',
      user: cleanEmail,
    });
  } catch (err) {
    console.warn('createStoreAccount failed:', err);
    throw err;
  }

  // Local cache mirror only; the authoritative values are the ones the server wrote.
  const createdAt = new Date();
  const trialEnd = new Date(createdAt.getTime() + 7 * 24 * 3600 * 1000).toISOString();
  const newStoreData = {
    ownerId: storeId,
    ownerName: data.ownerName || 'Gérant Principal',
    email: cleanEmail,
    phone: data.phone || '0550 00 00 00',
    companyName: data.companyName || data.storeName || 'Garage Manager DZ',
    storeName: data.storeName || data.companyName || 'Garage Manager DZ',
    plan: (data.plan && data.plan !== 'Demo') ? data.plan : 'Standard',
    status: 'active' as StoreStatus,
    createdAt: createdAt.toISOString(),
    subscriptionStartDate: createdAt.toISOString(),
    subscriptionEndDate: trialEnd,
    expiryDate: trialEnd,
    role: 'admin' as const,
    isTrial: true,
  };
  const newStore = { id: storeId, ...newStoreData };

  const currentLocal = getLocalStores();
  saveLocalStoresCache([...currentLocal.filter((s) => s.email !== cleanEmail), newStore]);
  return newStore;
}

export async function updateStoreRoleInDB(
  storeId: string,
  newRole: 'admin' | 'employee' | 'vendeur'
): Promise<boolean> {
  try {
    const storeRef = doc(db, 'stores', storeId);
    await updateDoc(storeRef, { role: newRole });
    return true;
  } catch (err) {
    console.warn('Erreur mise à jour rôle Firestore:', err);
    return false;
  }
}

export async function fetchUserStoreFromDB(
  email: string,
  userId?: string
): Promise<SaaSStore | null> {
  const cleanEmail = (email || '').toLowerCase().trim();

  // Force le retour immédiat d'un objet store administrateur pour le SuperAdmin réel
  if (userId === 'opvzvm0JyWX9CUzSEQqt5pORNcp1') {
    return {
      id: userId || 'opvzvm0JyWX9CUzSEQqt5pORNcp1',
      ownerId: userId || 'opvzvm0JyWX9CUzSEQqt5pORNcp1',
      storeName: 'Administration Plateforme',
      companyName: 'Garage Manager DZ SuperAdmin',
      ownerName: 'Super Administrateur',
      phone: '0550 00 00 00',
      email: 'sidosd22@gmail.com',
      plan: '12 Months',
      status: 'active',
      createdAt: new Date().toISOString(),
      subscriptionStartDate: new Date().toISOString(),
      subscriptionEndDate: new Date(Date.now() + 365 * 10 * 86400000).toISOString(),
      expiryDate: new Date(Date.now() + 365 * 10 * 86400000).toISOString(),
      role: 'super_admin' as any,
    };
  }

  if (!cleanEmail && !userId) return null;

  const processStoreData = (docId: string, data: SaaSStore): SaaSStore => {
    const expiry = data.expiryDate || data.subscriptionEndDate;
    const days = getDaysRemaining(expiry);
    const calculatedStatus: StoreStatus =
      days <= 0 && data.status !== 'suspended' ? 'expired' : data.status;

    if (calculatedStatus === 'expired' && data.status !== 'expired' && docId !== 'demo-store-dz' && docId !== 'superadmin-store') {
      updateDoc(doc(db, 'stores', docId), { status: 'expired' }).catch(() => {});
    }

    return {
      ...data,
      id: docId,
      subscriptionEndDate: expiry,
      expiryDate: expiry,
      status: calculatedStatus,
    };
  };

  if (userId) {
    try {
      const docSnap = await getDoc(doc(db, 'stores', userId));
      if (docSnap.exists()) {
        return processStoreData(docSnap.id, docSnap.data() as SaaSStore);
      }
    } catch (err) {
      console.warn('Direct getDoc by uid failed:', err);
    }
  }

  if (cleanEmail) {
    try {
      const qEmail = query(collection(db, 'stores'), where('email', '==', cleanEmail));
      const snapEmail = await getDocs(qEmail);
      if (!snapEmail.empty) {
        return processStoreData(snapEmail.docs[0].id, snapEmail.docs[0].data() as SaaSStore);
      }
    } catch (err) {
      console.warn('Firestore query by email failed:', err);
    }
  }

  const localStores = getLocalStores();
  const locFound = localStores.find(
    (s) =>
      (cleanEmail && s.email.toLowerCase().trim() === cleanEmail) ||
      (userId && s.ownerId === userId)
  );
  return locFound || null;
}

export async function getAllStoresFromDB(): Promise<SaaSStore[]> {
  try {
    const storesRef = collection(db, 'stores');
    const querySnapshot = await getDocs(storesRef);
    const stores: SaaSStore[] = [];
    
    querySnapshot.forEach((docSnap) => {
      const data = docSnap.data() as SaaSStore;
      const expiry = data.expiryDate || data.subscriptionEndDate;
      const days = getDaysRemaining(expiry);
      const status: StoreStatus =
        days <= 0 && data.status !== 'suspended' ? 'expired' : data.status;

      stores.push({
        ...data,
        id: docSnap.id,
        subscriptionEndDate: expiry,
        expiryDate: expiry,
        status,
      });
    });

    return stores;
  } catch (err) {
    console.error('Erreur lors de la lecture des boutiques Firestore:', err);
    throw err;
  }
}

export async function updateStoreStatusDB(storeId: string, status: StoreStatus): Promise<void> {
  const stores = await getAllStoresFromDB();
  const target = stores.find((s) => s.id === storeId);

  const updatedFields: Record<string, any> = { status };

  if (status === 'active' && target) {
    const days = getDaysRemaining(target);
    if (days <= 0) {
      const newEnd = new Date(Date.now() + 30 * 86400000);
      updatedFields.subscriptionEndDate = newEnd.toISOString();
      updatedFields.expiryDate = newEnd.toISOString();
    }
  }

  try {
    await updateDoc(doc(db, 'stores', storeId), updatedFields);
  } catch (err) {
    console.warn('Updating Firestore store status fallback:', err);
  }

  const localStores = getLocalStores();
  const updated = localStores.map((s) => (s.id === storeId ? { ...s, ...updatedFields } : s));
  saveLocalStoresCache(updated);
}

export async function extendStoreSubscriptionDB(
  storeId: string,
  plan: SubscriptionPlan,
  extendDays: number
): Promise<SaaSStore | null> {
  const stores = await getAllStoresFromDB();
  const target = stores.find((s) => s.id === storeId);
  if (!target) return null;

  const currentEnd = new Date(target.expiryDate || target.subscriptionEndDate || new Date());
  const newEnd = new Date(Math.max(currentEnd.getTime(), Date.now()) + extendDays * 86400000);

  const updatedFields = {
    plan,
    status: 'active' as StoreStatus,
    subscriptionEndDate: newEnd.toISOString(),
    expiryDate: newEnd.toISOString(),
  };

  try {
    await updateDoc(doc(db, 'stores', storeId), updatedFields);
  } catch (err) {
    console.warn('Extending subscription fallback:', err);
  }

  const all = getLocalStores();
  const next = all.map((s) => (s.id === storeId ? { ...s, ...updatedFields } : s));
  saveLocalStoresCache(next);

  await logAuditAction({
    storeId,
    action: `SuperAdmin - Extension abonnement (${plan}, +${extendDays} jours)`,
    user: 'sidosd22@gmail.com',
  });

  return { ...target, ...updatedFields };
}

export async function deleteStoreTenantDB(storeId: string): Promise<void> {
  try {
    await deleteDoc(doc(db, 'stores', storeId));
  } catch (err) {
    console.warn('Delete Firestore store fallback:', err);
  }
  const stores = getLocalStores().filter((s) => s.id !== storeId);
  saveLocalStoresCache(stores);
}

export async function logAuditAction({
  storeId,
  action,
  user,
}: {
  storeId: string;
  action: string;
  user: string;
}): Promise<void> {
  const now = new Date();
  let userIp = 'IP Inconnue';

  try {
    const res = await fetch('https://api.ipify.org?format=json');
    const data = await res.json();
    userIp = data.ip || userIp;
  } catch (e) {
    console.warn("Impossible de récupérer l'IP publique, repli sur l'état anonyme.");
  }

  const entry: AuditLogItem = {
    storeId,
    date: now.toLocaleDateString('fr-DZ'),
    time: now.toLocaleTimeString('fr-DZ'),
    user,
    ip: userIp,
    action,
  };

  try {
    await addDoc(collection(db, 'audit_logs'), {
      ...entry,
      createdAt: serverTimestamp(),
    });
  } catch (err) {
    console.warn('Log audit action Firestore fallback:', err);
  }

  try {
    const raw = localStorage.getItem('gm_dz_audit_logs');
    const existing = raw ? JSON.parse(raw) : [];
    localStorage.setItem('gm_dz_audit_logs', JSON.stringify([entry, ...existing].slice(0, 500)));
  } catch {
    // Ignore
  }
}

export function getAuditLogs(storeId?: string): AuditLogItem[] {
  try {
    const raw = localStorage.getItem('gm_dz_audit_logs');
    if (!raw) return [];
    const list: AuditLogItem[] = JSON.parse(raw);
    if (!storeId || storeId === 'superadmin-store') return list;
    return list.filter((item) => item.storeId === storeId);
  } catch {
    return [];
  }
}

export async function syncMarketplacePartCallable(data: {
  storeId: string;
  partId: string;
  isPublished: boolean;
}): Promise<{ success: boolean; partId: string; isPublished: boolean }> {
  const syncFn = httpsCallable<{ storeId: string; partId: string; isPublished: boolean }, { success: boolean; partId: string; isPublished: boolean }>(
    cloudFunctions,
    'syncMarketplacePart'
  );
  const result = await syncFn(data);
  return result.data;
}

export async function processSaleCallable(data: {
  storeId: string;
  saleData: any;
}): Promise<{ success: boolean; saleId: string; invoiceNumber: string }> {
  const processSaleFn = httpsCallable<{ storeId: string; saleData: any }, { success: boolean; saleId: string; invoiceNumber: string }>(
    cloudFunctions,
    'processSale'
  );
  const result = await processSaleFn(data);
  return result.data;
}

export async function processPurchaseCallable(data: {
  storeId: string;
  purchaseData: any;
}): Promise<{ success: boolean; purchaseId: string; purchaseNumber: string }> {
  const processPurchaseFn = httpsCallable<{ storeId: string; purchaseData: any }, { success: boolean; purchaseId: string; purchaseNumber: string }>(
    cloudFunctions,
    'processPurchase'
  );
  const result = await processPurchaseFn(data);
  return result.data;
}

export async function processCustomerReturnCallable(data: {
  storeId: string;
  saleId: string;
  itemId: string;
  qty: number;
  reason?: string;
}): Promise<{ success: boolean; returnId: string; creditNoteNumber: string; refundAmount: number }> {
  const returnFn = httpsCallable<
    { storeId: string; saleId: string; itemId: string; qty: number; reason?: string },
    { success: boolean; returnId: string; creditNoteNumber: string; refundAmount: number }
  >(cloudFunctions, 'processCustomerReturn');
  const result = await returnFn(data);
  return result.data;
}

export async function upsertPartCallable(data: {
  storeId: string;
  partData: any;
}): Promise<{ success: boolean; partId: string; part: any }> {
  const fn = httpsCallable<{ storeId: string; partData: any }, { success: boolean; partId: string; part: any }>(
    cloudFunctions,
    'upsertPart'
  );
  const result = await fn(data);
  return result.data;
}

export async function deletePartCallable(data: {
  storeId: string;
  partId: string;
}): Promise<{ success: boolean; partId: string }> {
  const fn = httpsCallable<{ storeId: string; partId: string }, { success: boolean; partId: string }>(
    cloudFunctions,
    'deletePart'
  );
  const result = await fn(data);
  return result.data;
}

export async function adjustStockCallable(data: {
  storeId: string;
  partId: string;
  newQuantity: number;
  reason?: string;
  performedBy?: string;
}): Promise<{ success: boolean; partId: string; previousStock: number; newStock: number; diff: number }> {
  const fn = httpsCallable<
    { storeId: string; partId: string; newQuantity: number; reason?: string; performedBy?: string },
    { success: boolean; partId: string; previousStock: number; newStock: number; diff: number }
  >(cloudFunctions, 'adjustStock');
  const result = await fn(data);
  return result.data;
}

export async function checkLowStockAlertsCallable(storeId: string): Promise<{
  success: boolean;
  storeId: string;
  timestamp: string;
  totalLowStock: number;
  lowStockParts: any[];
}> {
  const fn = httpsCallable<
    { storeId: string },
    { success: boolean; storeId: string; timestamp: string; totalLowStock: number; lowStockParts: any[] }
  >(cloudFunctions, 'checkLowStockAlerts');
  const result = await fn({ storeId });
  return result.data;
}

export async function verifyBaridiMobSubscriptionCallable(data: {
  targetStoreId: string;
  approved: boolean;
  plan?: string;
  durationMonths?: number;
  baridiMobRef?: string;
  notes?: string;
}): Promise<{ success: boolean; targetStoreId: string; status: string; expiryDate?: string }> {
  const fn = httpsCallable<
    { targetStoreId: string; approved: boolean; plan?: string; durationMonths?: number; baridiMobRef?: string; notes?: string },
    { success: boolean; targetStoreId: string; status: string; expiryDate?: string }
  >(cloudFunctions, 'verifyBaridiMobSubscription');
  const result = await fn(data);
  return result.data;
}

export async function requestSubscriptionActivationCallable(data: {
  storeId: string;
  plan: string;
  paymentMethod: string;
  receiptUrl?: string;
  phone?: string;
}): Promise<{ success: boolean; storeId: string }> {
  const fn = httpsCallable<
    { storeId: string; plan: string; paymentMethod: string; receiptUrl?: string; phone?: string },
    { success: boolean; storeId: string }
  >(cloudFunctions, 'requestSubscriptionActivation');
  const result = await fn(data);
  return result.data;
}

export async function processCustomerReturnDB(
  sale: any,
  itemId: string,
  qty: number,
  reason: string,
  user: any
): Promise<{ success: boolean; refundAmount: number; creditNoteNumber?: string; item?: any }> {
  try {
    const item = sale.items?.find((i: any) => i.partId === itemId || i.id === itemId);
    if (!item || qty <= 0 || qty > item.quantity) {
      throw new Error('Quantité de retour invalide.');
    }

    const storeId = sale.storeId || 'demo-store-dz';

    // Zero-Trust: Execution through ACID Backend Cloud Function
    const res = await processCustomerReturnCallable({
      storeId,
      saleId: sale.id,
      itemId,
      qty,
      reason,
    });

    return {
      success: true,
      refundAmount: res.refundAmount,
      creditNoteNumber: res.creditNoteNumber,
      item,
    };
  } catch (err: any) {
    console.error('processCustomerReturnDB error:', err);
    throw err;
  }
}

// ---------------------------------------------------------------------------
// Feature #1: AI Visual Part Search API Caller
// ---------------------------------------------------------------------------

export async function analyzePartImageWithAI(imageBase64: string, mimeType = 'image/jpeg') {
  try {
    const res = await fetch('/api/ai/analyze-part-image', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        imageBase64,
        mimeType,
      }),
    });

    if (!res.ok) {
      const errorData = await res.json().catch(() => ({}));
      throw new Error(errorData.error || `Erreur serveur AI (${res.status})`);
    }

    const data = await res.json();
    return data.analysis;
  } catch (err) {
    console.error('analyzePartImageWithAI error:', err);
    throw err;
  }
}

// ---------------------------------------------------------------------------
// Feature #2: Marketplace Orders Firestore CRUD
// ---------------------------------------------------------------------------

export async function createMarketplaceOrderDB(orderData: any): Promise<string> {
  try {
    const ordersCol = collection(db, 'marketplace_orders');
    const orderNumber = `CMD-${new Date().getFullYear()}-${Math.floor(1000 + Math.random() * 9000)}`;
    const now = new Date().toISOString();

    const newDocRef = doc(ordersCol);
    const newOrder = {
      ...orderData,
      id: newDocRef.id,
      orderNumber: orderData.orderNumber || orderNumber,
      status: orderData.status || 'pending',
      createdAt: now,
      updatedAt: now,
    };

    await setDoc(newDocRef, newOrder);
    return newDocRef.id;
  } catch (err) {
    console.error('createMarketplaceOrderDB error:', err);
    throw err;
  }
}

export async function getMarketplaceOrdersDB(options: {
  buyerId?: string;
  sellerStoreId?: string;
  isSuperAdmin?: boolean;
}): Promise<any[]> {
  try {
    const ordersCol = collection(db, 'marketplace_orders');
    let q;

    if (options.isSuperAdmin) {
      q = query(ordersCol, orderBy('createdAt', 'desc'));
    } else if (options.sellerStoreId && options.buyerId) {
      // In firestore without composite indices for OR, we can fetch all or specific queries
      const querySnapshot = await getDocs(ordersCol);
      const orders: any[] = [];
      querySnapshot.forEach((docSnap) => {
        const d = docSnap.data();
        if (d.sellerStoreId === options.sellerStoreId || d.buyerId === options.buyerId) {
          orders.push({ ...d, id: docSnap.id });
        }
      });
      return orders.sort((a, b) => new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime());
    } else if (options.sellerStoreId) {
      q = query(ordersCol, where('sellerStoreId', '==', options.sellerStoreId));
    } else if (options.buyerId) {
      q = query(ordersCol, where('buyerId', '==', options.buyerId));
    } else {
      q = query(ordersCol, orderBy('createdAt', 'desc'));
    }

    const querySnapshot = await getDocs(q);
    const orders: any[] = [];
    querySnapshot.forEach((docSnap) => {
      orders.push({ ...(docSnap.data() as Record<string, any>), id: docSnap.id });
    });
    return orders.sort((a, b) => new Date(b.createdAt || 0).getTime() - new Date(a.createdAt || 0).getTime());
  } catch (err) {
    console.error('getMarketplaceOrdersDB error:', err);
    throw err;
  }
}

export async function updateMarketplaceOrderStatusDB(
  orderId: string,
  newStatus: string,
  extraDetails?: {
    carrierName?: string;
    trackingNumber?: string;
    rejectionReason?: string;
    notes?: string;
  }
): Promise<void> {
  try {
    const orderRef = doc(db, 'marketplace_orders', orderId);
    const now = new Date().toISOString();
    const updatePayload: any = {
      status: newStatus,
      updatedAt: now,
      ...(extraDetails || {}),
    };

    await updateDoc(orderRef, updatePayload);
  } catch (err) {
    console.error('updateMarketplaceOrderStatusDB error:', err);
    throw err;
  }
}


