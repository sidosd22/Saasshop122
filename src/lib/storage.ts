import {
  collection,
  doc,
  getDoc,
  getDocs,
  setDoc,
  deleteDoc,
  writeBatch
} from 'firebase/firestore';
import { db } from './firebase';
import {
  initialAutoParts,
  initialBrands,
  initialCashTransactions,
  initialCategories,
  initialCustomers,
  initialPurchases,
  initialSales,
  initialStoreSettings,
  initialSuppliers,
  initialUsers
} from '../data/mockData';
import {
  AutoPart,
  Brand,
  CashTransaction,
  Category,
  Customer,
  Purchase,
  Sale,
  StockMovement,
  StoreSettings,
  Supplier,
  User
} from '../types';

export const STORAGE_KEYS = {
  CURRENT_USER: 'garage_manager_current_user',
  STORES: 'garage_manager_stores'
};

export function getLocalData<T>(key: string, defaultValue: T): T {
  try {
    const raw = localStorage.getItem(key);
    if (!raw) return defaultValue;
    return JSON.parse(raw) as T;
  } catch {
    return defaultValue;
  }
}

export function setLocalData<T>(key: string, data: T): void {
  try {
    localStorage.setItem(key, JSON.stringify(data));
  } catch {
    // ignore
  }
}

export async function initializeStoreCollections(storeId: string, email: string): Promise<void> {
  const batch = writeBatch(db);
  const now = new Date().toISOString();

  const defaultSettings: StoreSettings = {
    ...initialStoreSettings,
    storeName: "Ma Boutique Pièces",
    email: email
  };

  const settingsRef = doc(db, `stores/${storeId}/settings/current`);
  batch.set(settingsRef, defaultSettings);

  initialCategories.forEach(cat => {
    const ref = doc(db, `stores/${storeId}/categories/${cat.id}`);
    batch.set(ref, cat);
  });

  initialBrands.forEach(brand => {
    const ref = doc(db, `stores/${storeId}/brands/${brand.id}`);
    batch.set(ref, brand);
  });

  await batch.commit();
}

export async function fetchFullStoreData(storeId: string) {
  const fetchSubcol = async <T>(subcolName: string, fallbackData: T[]): Promise<T[]> => {
    try {
      const snap = await getDocs(collection(db, 'stores', storeId, subcolName));
      if (!snap.empty) {
        return snap.docs.map((d) => ({ id: d.id, ...d.data() } as T));
      }
    } catch (e) {
      console.warn(`[storage.ts] Error loading subcollection ${subcolName}:`, e);
    }
    const local = getLocalData<T[]>(`autoparts_dz_${subcolName}_${storeId}`, []);
    if (local && local.length > 0) return local;
    return fallbackData;
  };

  const [
    parts,
    categories,
    brands,
    customers,
    suppliers,
    sales,
    purchases,
    cashTransactions,
    movements
  ] = await Promise.all([
    fetchSubcol<AutoPart>('parts', initialAutoParts),
    fetchSubcol<Category>('categories', initialCategories),
    fetchSubcol<Brand>('brands', initialBrands),
    fetchSubcol<Customer>('customers', initialCustomers),
    fetchSubcol<Supplier>('suppliers', initialSuppliers),
    fetchSubcol<Sale>('sales', initialSales),
    fetchSubcol<Purchase>('purchases', initialPurchases),
    fetchSubcol<CashTransaction>('cashTransactions', initialCashTransactions),
    fetchSubcol<StockMovement>('stockMovements', []),
  ]);

  return {
    parts,
    categories,
    brands,
    customers,
    suppliers,
    sales,
    purchases,
    cashTransactions,
    movements,
  };
}

export async function saveStoreSubDoc(storeId: string, subcolName: string, docData: any): Promise<void> {
  if (!storeId || !subcolName || !docData?.id) return;
  try {
    const docRef = doc(db, 'stores', storeId, subcolName, docData.id);
    await setDoc(docRef, docData, { merge: true });
  } catch (err) {
    console.warn(`[storage.ts] Error saving ${subcolName}/${docData.id}:`, err);
  }
}

export async function saveStoreSubDocsBatch(storeId: string, subcolName: string, docsArray: any[]): Promise<void> {
  if (!storeId || !subcolName || !docsArray || docsArray.length === 0) return;
  try {
    const batch = writeBatch(db);
    docsArray.forEach((item) => {
      if (item.id) {
        const docRef = doc(db, 'stores', storeId, subcolName, item.id);
        batch.set(docRef, item, { merge: true });
      }
    });
    await batch.commit();
  } catch (err) {
    console.warn(`[storage.ts] Error batch saving ${subcolName}:`, err);
  }
}

export async function deleteStoreSubDoc(storeId: string, subcolName: string, docId: string): Promise<void> {
  if (!storeId || !subcolName || !docId) return;
  try {
    const docRef = doc(db, 'stores', storeId, subcolName, docId);
    await deleteDoc(docRef);
  } catch (err) {
    console.warn(`[storage.ts] Error deleting ${subcolName}/${docId}:`, err);
  }
}
