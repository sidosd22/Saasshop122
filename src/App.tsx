import React, { useState, useEffect, useMemo } from 'react';
import { collection, getDocs, doc, setDoc, deleteDoc } from 'firebase/firestore';
import {
  auth,
  db,
  ensureSuperAdminAndDemoStore,
  fetchUserStoreFromDB,
  updateStoreRoleInDB,
  SaaSStore,
  getDaysRemaining,
  syncMarketplacePartCallable,
  processSaleCallable,
  processPurchaseCallable,
  processCustomerReturnCallable,
  adjustStockCallable,
  upsertPartCallable,
  deletePartCallable,
} from './lib/firebase';
import { onAuthStateChanged, signOut, User as FirebaseUser } from 'firebase/auth';
import {
  getLocalData,
  setLocalData,
  STORAGE_KEYS,
  fetchFullStoreData,
  saveStoreSubDoc,
  saveStoreSubDocsBatch,
  deleteStoreSubDoc,
} from './lib/storage';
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
  User,
  ActiveTab,
  SUPPORTED_CURRENCIES,
  Mechanic,
  WorkshopJobCard,
} from './types';
import { initialMechanics, initialJobCards } from './data/mockData';

// Page Components
import { Navbar } from './components/Navbar';
import { Sidebar } from './components/Sidebar';
import { Dashboard } from './components/Dashboard';
import { POS } from './components/Sales/POS';
import { ProductList } from './components/Inventory/ProductList';
import { CategoriesBrands } from './components/Inventory/CategoriesBrands';
import { SalesHistory } from './components/Sales/SalesHistory';
import { PurchaseHistory } from './components/Purchases/PurchaseHistory';
import { Customers } from './components/People/Customers';
import { Suppliers } from './components/People/Suppliers';
import { CashRegister } from './components/Finance/CashRegister';
import { StockMovements } from './components/Finance/StockMovements';
import { ReportsStats } from './components/Reports/ReportsStats';
import { AuthScreen } from './components/Auth/AuthScreen';
import { SuperAdminDashboard } from './components/Admin/SuperAdminDashboard';
import { Marketplace } from './components/Marketplace';
import { MechanicsDirectory } from './components/Mechanics/MechanicsDirectory';
import { MechanicDashboard } from './components/Mechanics/MechanicDashboard';

// Modals
import { ProductFormModal } from './components/Inventory/ProductFormModal';
import { BarcodePrintModal } from './components/Inventory/BarcodePrintModal';
import { LoginModal } from './components/LoginModal';

export default function App() {
  // Firebase Auth & SaaS Store state
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null);
  const [authLoading, setAuthLoading] = useState<boolean>(true);
  const [currentStore, setCurrentStore] = useState<SaaSStore | null>(null);
  const [isSuperAdmin, setIsSuperAdmin] = useState<boolean>(false);
  const [showSuperAdmin, setShowSuperAdmin] = useState<boolean>(false);

  useEffect(() => {
    ensureSuperAdminAndDemoStore();
    const unsubscribe = onAuthStateChanged(auth, async (user) => {
      setFirebaseUser(user);
      if (user && user.email) {
        console.log('Firebase Auth active session:', { uid: user.uid, email: user.email });
        const tokenResult = await user.getIdTokenResult().catch(() => null);
        const isSA =
          (user.email.toLowerCase() === 'sidosd22@gmail.com' && tokenResult?.claims?.email_verified === true) ||
          user.uid === 'opvzvm0JyWX9CUzSEQqt5pORNcp1' ||
          tokenResult?.claims?.role === 'super_admin';

        // Garantir l'état Super Admin sans bloquer l'accès à l'application principale
        setIsSuperAdmin(isSA);
        try {
          const savedView = localStorage.getItem('gm_dz_view_mode');
          if (savedView === 'super_admin' && isSA) {
            setShowSuperAdmin(true);
          } else {
            setShowSuperAdmin(false);
          }
        } catch {
          setShowSuperAdmin(false);
        }

        try {
          const store = await fetchUserStoreFromDB(user.email, user.uid);
          if (store) {
            setCurrentStore(store);
            if (store.storeName) {
              setSettings((prev) => ({
                ...prev,
                storeName: store.storeName,
                email: store.email || user.email || prev.email,
                phone: store.phone || prev.phone,
              }));
            }
          } else if (isSA) {
            const adminStore: SaaSStore = {
              id: user.uid,
              ownerId: user.uid,
              storeName: 'Garage Manager DZ - Administration',
              companyName: 'Garage Manager DZ SaaS HQ',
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
            setCurrentStore(adminStore);
          }

          const activeUser: User = {
            id: user.uid,
            name: isSA ? 'Super Administrateur' : (store?.ownerName || user.displayName || 'Gérant Principal'),
            email: user.email,
            role: isSA ? 'super_admin' : (store?.role || 'admin'),
            avatar: user.photoURL || undefined,
          };
          setCurrentUser(activeUser);
          setLocalData(STORAGE_KEYS.CURRENT_USER, activeUser);
          try {
            localStorage.setItem('autoparts_dz_current_user', JSON.stringify(activeUser));
            localStorage.setItem('gm_dz_current_user', JSON.stringify(activeUser));
          } catch (e) {
            // ignore
          }
        } catch (err) {
          console.error('Error fetching tenant store:', err);
          if (isSA) {
            const superAdminStore: SaaSStore = {
              id: user.uid,
              ownerId: user.uid,
              storeName: 'Garage Manager DZ - Administration',
              companyName: 'Garage Manager DZ SaaS HQ',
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
            setCurrentStore(superAdminStore);
            setIsSuperAdmin(true);
            setShowSuperAdmin(true);

            const saUser: User = {
              id: user.uid,
              name: 'Super Administrateur',
              email: user.email,
              role: 'super_admin',
              avatar: user.photoURL || undefined,
            };
            setCurrentUser(saUser);
            setLocalData(STORAGE_KEYS.CURRENT_USER, saUser);
          } else {
            const fallbackUser: User = {
              id: user.uid,
              name: user.displayName || 'Gérant Principal',
              email: user.email,
              role: 'admin',
              avatar: user.photoURL || undefined,
            };
            setCurrentUser(fallbackUser);
            setLocalData(STORAGE_KEYS.CURRENT_USER, fallbackUser);
          }
        }
      } else {
        console.log('[Auth] No active Firebase user session detected. Checking saved local session...');
        const savedUser =
          getLocalData<User>(STORAGE_KEYS.CURRENT_USER, null as any) ||
          getLocalData<User>('autoparts_dz_current_user', null as any) ||
          getLocalData<User>('gm_dz_current_user', null as any);

        if (savedUser && savedUser.email) {
          console.log('[Auth] Session locale restaurée:', savedUser.email);
          // Privileges are never restored from localStorage (it is editable by anyone).
          // Super admin requires a verified Firebase session, handled in the auth listener above.
          if (savedUser.role === 'super_admin') {
            savedUser.role = 'admin';
          }
          setCurrentUser(savedUser);
          setIsSuperAdmin(false);
          setShowSuperAdmin(false);
        } else {
          setFirebaseUser(null);
          setCurrentUser({ id: '', name: '', email: '', role: 'vendeur' });
          setCurrentStore(null);
          setIsSuperAdmin(false);
          setShowSuperAdmin(false);
        }
      }
      setAuthLoading(false);
    });
    return () => unsubscribe();
  }, []);

  const handleLogout = async () => {
    try {
      await signOut(auth);
    } catch (err) {
      console.error('Logout error:', err);
    }
    localStorage.removeItem(STORAGE_KEYS.CURRENT_USER);
    localStorage.removeItem('autoparts_dz_current_user');
    localStorage.removeItem('gm_dz_current_user');
    setFirebaseUser(null);
    setCurrentUser({ id: '', name: '', email: '', role: 'vendeur' });
    setCurrentStore(null);
    setIsSuperAdmin(false);
    setShowSuperAdmin(false);
  };

  const [darkMode, setDarkMode] = useState<boolean>(() => {
    return getLocalData<boolean>('autoparts_dz_theme', true);
  });

  const [settings, setSettings] = useState<StoreSettings>(() => {
    return getLocalData<StoreSettings>('autoparts_dz_settings', {
      storeName: 'Garage Manager DZ',
      address: 'Cité 1000 Logements',
      city: 'Oran, Algérie',
      phone: '041 23 45 67',
      email: 'contact@garagemanager.dz',
      rcNumber: '31/00-1234567B16',
      nifNumber: '001631012345678',
      nisNumber: '1992310100456',
      currencySymbol: 'DA',
      lowStockThresholdDefault: 5,
    });
  });

  const [currentUser, setCurrentUser] = useState<User>(() =>
    getLocalData<User>(STORAGE_KEYS.CURRENT_USER, {
      id: '',
      name: '',
      email: '',
      role: 'vendeur',
    })
  );

  const isBuyerGuest = Boolean(
    currentUser?.role === 'acheteur' ||
    currentUser?.isBuyerGuest ||
    currentUser?.email === 'acheteur@garagemanager.dz'
  );

  const isExpiredStore = useMemo(() => {
    if (!currentStore || isSuperAdmin || isBuyerGuest || currentUser?.email?.toLowerCase() === 'sidosd22@gmail.com') return false;
    const days = getDaysRemaining(currentStore);
    return currentStore.status === 'expired' || currentStore.status === 'suspended' || days <= 0;
  }, [currentStore, isSuperAdmin, isBuyerGuest, currentUser]);

  // Main Application State
  const [activeTab, setActiveTab] = useState<ActiveTab>(() => {
    const user = getLocalData<User>(STORAGE_KEYS.CURRENT_USER, { id: '', name: '', email: '', role: 'vendeur' });
    if (user?.role === 'acheteur' || user?.isBuyerGuest || user?.email === 'acheteur@garagemanager.dz') {
      return 'marketplace';
    }
    return 'dashboard';
  });

  // Changement d'onglet sans altérer la session
  const handleTabChange = (tab: ActiveTab) => {
    setActiveTab(tab);
  };

  // Force marketplace tab for guest buyers
  useEffect(() => {
    if (isBuyerGuest && activeTab !== 'marketplace') {
      setActiveTab('marketplace');
    }
  }, [isBuyerGuest, activeTab]);

  const [parts, setParts] = useState<AutoPart[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [brands, setBrands] = useState<Brand[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [sales, setSales] = useState<Sale[]>([]);
  const [purchases, setPurchases] = useState<Purchase[]>([]);
  const [cashTransactions, setCashTransactions] = useState<CashTransaction[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [marketplaceParts, setMarketplaceParts] = useState<AutoPart[]>([]);
  const [mechanics, setMechanics] = useState<Mechanic[]>(() =>
    getLocalData<Mechanic[]>('autoparts_dz_mechanics', initialMechanics)
  );
  const [jobCards, setJobCards] = useState<WorkshopJobCard[]>(() =>
    getLocalData<WorkshopJobCard[]>('autoparts_dz_job_cards', initialJobCards)
  );

  const [globalSearchQuery, setGlobalSearchQuery] = useState('');

  // Modals Visibility
  const [isAuthModalOpen, setIsAuthModalOpen] = useState(false);
  const [isProductFormOpen, setIsProductFormOpen] = useState(false);
  const [editingPart, setEditingPart] = useState<AutoPart | null>(null);
  const [barcodePrintPart, setBarcodePrintPart] = useState<AutoPart | null>(null);
  const [publishingPartId, setPublishingPartId] = useState<string | null>(null);

  // Sync Dark Mode to DOM
  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark');
    } else {
      document.documentElement.classList.remove('dark');
    }
    setLocalData('autoparts_dz_theme', darkMode);
  }, [darkMode]);

  // Active Store ID
  const storeId = currentStore?.id || 'demo-store-dz';

  // Load Store Subcollections from Firestore on store change / login
  useEffect(() => {
    if (!storeId) return;

    let isMounted = true;
    fetchFullStoreData(storeId).then((data) => {
      if (!isMounted) return;
      setParts(data.parts);
      setCategories(data.categories);
      setBrands(data.brands);
      setCustomers(data.customers);
      setSuppliers(data.suppliers);
      setSales(data.sales);
      setPurchases(data.purchases);
      setCashTransactions(data.cashTransactions);
      setMovements(data.movements);
    });

    return () => {
      isMounted = false;
    };
  }, [storeId]);

  // Synchroniser le stock à l'onglet 'stock' et préserver le localStorage de la session utilisateur
  useEffect(() => {
    if (activeTab === 'stock' && storeId) {
      getDocs(collection(db, 'stores', storeId, 'parts'))
        .then((snap) => {
          if (!snap.empty) {
            const freshParts = snap.docs.map((d) => ({ id: d.id, ...d.data() } as AutoPart));
            setParts(freshParts);
          }
        })
        .catch((err) => {
          console.warn('Erreur lors du rafraîchissement du stock:', err);
        });
    }

    // Préserver la session utilisateur dans le localStorage lors du changement d'onglet
    if (currentUser && currentUser.email) {
      setLocalData(STORAGE_KEYS.CURRENT_USER, currentUser);
      try {
        localStorage.setItem('autoparts_dz_current_user', JSON.stringify(currentUser));
        localStorage.setItem('gm_dz_current_user', JSON.stringify(currentUser));
      } catch (e) {
        // ignore
      }
    }
  }, [activeTab, storeId, currentUser]);

  // Charger les pièces globales du marché lorsque l'onglet change et fusionner avec le stock local du propriétaire
  useEffect(() => {
    if (activeTab === 'marketplace') {
      getDocs(collection(db, 'global_marketplace'))
        .then((snap) => {
          const globalParts = snap.docs.map((d) => ({ id: d.id, ...d.data() } as AutoPart));
          // Fusionner les pièces du marché avec les pièces locales du propriétaire pour affichage immédiat
          const mergedMap = new Map<string, AutoPart>();
          globalParts.forEach((p) => mergedMap.set(p.id, p));
          parts.forEach((p) => {
            if (p.storeId === storeId || !p.storeId) {
              mergedMap.set(p.id, {
                ...p,
                storeId: storeId,
                storeName: settings.storeName || currentStore?.storeName || 'Magasin Auto DZ',
                storePhone: settings.phone || currentStore?.phone || '',
                storePlan: currentStore?.plan || 'Standard',
                regionalHubId: settings.regionalHubId || 'ain_mlila',
                regionalHubName: settings.regionalHubName || "Aïn M'lila (Marché Régional)",
              });
            }
          });
          setMarketplaceParts(Array.from(mergedMap.values()));
        })
        .catch((err) => {
          console.warn('Erreur lors du chargement de global_marketplace:', err);
          // Fallback sur les pièces locales si offline ou erreur
          setMarketplaceParts(parts);
        });
    }
  }, [activeTab, storeId, parts, settings, currentStore]);

  // Calculated Totals
  const cashBalance = useMemo(() => {
    return cashTransactions.reduce((sum, t) => sum + t.amount, 0);
  }, [cashTransactions]);

  const lowStockCount = useMemo(() => {
    return parts.filter((p) => p.stockQuantity <= p.minStockAlert).length;
  }, [parts]);

  // Currency Switcher Handler
  const handleCurrencyChange = (currencyCode: string) => {
    const currencyObj = SUPPORTED_CURRENCIES.find((c) => c.code === currencyCode);
    if (currencyObj) {
      const updatedSettings: StoreSettings = {
        ...settings,
        currencySymbol: currencyObj.symbol,
        countryCode: currencyObj.code,
      };
      setSettings(updatedSettings);
      setLocalData('autoparts_dz_settings', updatedSettings);
      if (storeId) {
        saveStoreSubDoc(storeId, 'settings', { id: 'main', ...updatedSettings }).catch((err) =>
          console.warn('Could not sync currency settings to DB:', err)
        );
      }
    }
  };

  // Handlers for Inventory
  const handleSavePart = async (partData: Partial<AutoPart>) => {
    let updatedParts: AutoPart[];
    let newPart: AutoPart;
    let newMov: StockMovement | null = null;

    if (partData.id) {
      updatedParts = parts.map((p) => (p.id === partData.id ? ({ ...p, ...partData } as AutoPart) : p));
      newPart = updatedParts.find((p) => p.id === partData.id)!;
    } else {
      const selectedCat = categories.find((c) => c.id === partData.categoryId);
      const selectedBrand = brands.find((b) => b.id === partData.brandId);
      const retailPrice = partData.sellingPriceRetail ?? partData.sellingPrice ?? 0;
      const wholesalePrice = partData.sellingPriceWholesale ?? retailPrice;
      const location = partData.locationShelf || partData.location || '';
      const models = partData.compatibleModels || partData.compatibleVehicles || [];

      newPart = {
        id: `prt-${Date.now()}`,
        name: partData.name || '',
        referenceOEM: partData.referenceOEM || '',
        barcode: partData.barcode || '',
        categoryId: partData.categoryId || '',
        categoryName: selectedCat?.name || partData.categoryName || '',
        brandId: partData.brandId || '',
        brandName: selectedBrand?.name || partData.brandName || '',
        compatibleModels: models,
        compatibleVehicles: models,
        purchasePrice: Number(partData.purchasePrice || 0),
        sellingPriceRetail: Number(retailPrice),
        sellingPriceWholesale: Number(wholesalePrice),
        sellingPrice: Number(retailPrice),
        stockQuantity: Number(partData.stockQuantity || 0),
        minStockAlert: Number(partData.minStockAlert || 5),
        locationShelf: location,
        location: location,
        unit: partData.unit || 'Pièce',
        description: partData.description || '',
        notes: partData.notes || '',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
      };
      updatedParts = [newPart, ...parts];

      newMov = {
        id: `mov-${Date.now()}`,
        partId: newPart.id,
        partName: newPart.name,
        referenceOEM: newPart.referenceOEM,
        type: 'entree_achat',
        quantityChange: newPart.stockQuantity,
        previousStock: 0,
        newStock: newPart.stockQuantity,
        date: new Date().toISOString(),
        performedBy: currentUser?.name || 'Gérant Principal',
        notes: 'Création fiche produit',
      };
    }

    try {
      const res = await upsertPartCallable({
        storeId,
        partData: newPart,
      });
      const savedPart = res.part || newPart;
      const updatedParts = [savedPart, ...parts];
      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));

      if (newMov) {
        setMovements([newMov, ...movements]);
      }
    } catch (err: any) {
      console.error("خطأ أثناء حفظ القطعة عبر الخادم:", err);
      alert(`Erreur serveur lors de la création de la pièce: ${err?.message || 'Échec'}`);
    }
  };

  const handleDeletePart = async (partId: string) => {
    try {
      await deletePartCallable({
        storeId,
        partId,
      });
      const updated = parts.filter((p) => p.id !== partId);
      setParts(updated);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updated));
    } catch (err: any) {
      console.error(`[App.tsx ERROR] Failed to delete part via Cloud Function:`, err);
      alert(`Erreur de suppression: ${err?.message || 'Échec serveur'}`);
    }
  };

  const handleUpdateStockQty = async (partId: string, newQty: number) => {
    try {
      await adjustStockCallable({
        storeId,
        partId,
        newQuantity: newQty,
        reason: 'Ajustement rapide du stock',
        performedBy: currentUser.name,
      });

      const updatedParts = parts.map((p) => {
        if (p.id === partId) {
          return { ...p, stockQuantity: newQty, updatedAt: new Date().toISOString() };
        }
        return p;
      });

      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));
    } catch (err: any) {
      console.error('[adjustStock] error:', err);
      alert(`Erreur lors de l'ajustement du stock: ${err?.message || 'Échec'}`);
    }
  };

  const handleToggleMarketplacePublish = async (part: AutoPart) => {
    const updatedStatus = !part.isPublishedToMarketplace;
    const now = new Date().toISOString();

    const updatedPart: AutoPart = {
      ...part,
      isPublishedToMarketplace: updatedStatus,
      storeId: storeId,
      storeName: settings.storeName || currentStore?.storeName || 'Magasin Auto DZ',
      storePhone: settings.phone || currentStore?.phone || '',
      storePlan: currentStore?.plan || 'Standard',
      regionalHubId: settings.regionalHubId || 'ain_mlila',
      regionalHubName: settings.regionalHubName || "Aïn M'lila (Marché Régional)",
      updatedAt: now,
    };

    setPublishingPartId(part.id);

    try {
      // 1. Toujours synchroniser la pièce dans le sous-document de la boutique (requis par syncMarketplacePart)
      await saveStoreSubDoc(storeId, 'parts', updatedPart);

      // 2. Appel serveur sécurisé à la Cloud Function syncMarketplacePart
      await syncMarketplacePartCallable({
        storeId,
        partId: part.id,
        isPublished: updatedStatus,
      });

      // 3. Mise à jour de l'état local et cache uniquement en cas de succès
      const updatedParts = parts.map((p) => (p.id === part.id ? updatedPart : p));
      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));
    } catch (err: any) {
      console.error('Erreur lors de la synchronisation marketplace via Cloud Function:', err);
      // Revert subcollection document en cas d'échec
      await saveStoreSubDoc(storeId, 'parts', part).catch(() => {});
      alert(`Erreur de publication Marketplace : ${err?.message || err?.code || 'Erreur inconnue'}`);
    } finally {
      setPublishingPartId(null);
    }
  };

  const handleProcessReturn = async (sale: Sale, returnedItemId: string, qty: number, reason: string) => {
    const item = sale.items.find((i) => i.partId === returnedItemId);
    if (!item || qty <= 0 || qty > item.quantity) return alert('Quantité de retour invalide.');

    try {
      const res = await processCustomerReturnCallable({
        storeId,
        saleId: sale.id,
        itemId: returnedItemId,
        qty,
        reason,
      });

      // Update parts locally upon verified server execution
      const updatedParts = parts.map((p) => {
        if (p.id === returnedItemId) {
          return { ...p, stockQuantity: p.stockQuantity + qty, updatedAt: new Date().toISOString() };
        }
        return p;
      });
      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));

      alert(`Le retour a été validé avec succès (${res.creditNoteNumber || 'AVR'}). Montant remboursé: ${res.refundAmount} DA`);
    } catch (err: any) {
      console.error('[processCustomerReturn] server error:', err);
      alert(`Erreur lors du retour client: ${err?.message || 'Échec de la transaction'}`);
    }
  };

  // Handlers for Sales (Server-Authoritative Zero-Trust)
  const handleCompleteSale = async (sale: Sale) => {
    try {
      const res = await processSaleCallable({
        storeId,
        saleData: sale,
      });

      const serverInvoiceNumber = res.invoiceNumber || sale.invoiceNumber;
      const verifiedSale: Sale = {
        ...sale,
        id: res.saleId || sale.id,
        invoiceNumber: serverInvoiceNumber,
      };

      const updatedSales = [verifiedSale, ...sales];
      setSales(updatedSales);
      localStorage.setItem(`autoparts_dz_sales_${storeId}`, JSON.stringify(updatedSales));

      const updatedParts = parts.map((p) => {
        const soldItem = sale.items.find((item) => item.partId === p.id);
        if (soldItem) {
          const newQty = Math.max(0, p.stockQuantity - soldItem.quantity);
          return { ...p, stockQuantity: newQty };
        }
        return p;
      });
      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));

      if (sale.paidAmount > 0) {
        const cashTrans: CashTransaction = {
          id: `csh-${Date.now()}`,
          date: sale.date,
          type: 'entree_vente',
          category: 'Vente Comptoir',
          amount: sale.paidAmount,
          description: `Encaissement Facture ${serverInvoiceNumber} (${sale.customerName})`,
          relatedDocRef: serverInvoiceNumber,
          performedBy: currentUser.name,
        };
        setCashTransactions([cashTrans, ...cashTransactions]);
      }

      if (sale.customerId && sale.dueAmount > 0) {
        setCustomers(customers.map((c) => {
          if (c.id === sale.customerId) {
            return {
              ...c,
              debt: c.debt + sale.dueAmount,
              totalPurchases: c.totalPurchases + sale.totalAmount,
            };
          }
          return c;
        }));
      }

      return { success: true, invoiceNumber: serverInvoiceNumber };
    } catch (err: any) {
      console.error('[processSale] Transaction failed:', err);
      alert(`Échec de la vente: ${err?.message || 'Transaction refusée par le serveur'}`);
      throw err;
    }
  };

  const handleSettleCustomerDebt = (customerId: string, amountPaid: number) => {
    const cust = customers.find((c) => c.id === customerId);
    if (!cust) return;

    let updatedCust: Customer | null = null;
    const updatedCustomers = customers.map((c) => {
      if (c.id === customerId) {
        updatedCust = { ...c, debt: Math.max(0, c.debt - amountPaid) };
        return updatedCust;
      }
      return c;
    });
    setCustomers(updatedCustomers);
    if (updatedCust) saveStoreSubDoc(storeId, 'customers', updatedCust);

    const cashTrans: CashTransaction = {
      id: `csh-${Date.now()}`,
      date: new Date().toISOString(),
      type: 'reglement_client',
      category: 'Règlement Client',
      amount: amountPaid,
      description: `Règlement de crédit par ${cust.name}`,
      performedBy: currentUser.name,
    };
    const updatedCash = [cashTrans, ...cashTransactions];
    setCashTransactions(updatedCash);
    saveStoreSubDoc(storeId, 'cashTransactions', cashTrans);
  };

  const handleAddCustomerDebt = (customerId: string, amount: number) => {
    const cust = customers.find((c) => c.id === customerId);
    if (!cust || amount <= 0) return;

    let updatedCust: Customer | null = null;
    const updatedCustomers = customers.map((c) => {
      if (c.id === customerId) {
        updatedCust = { ...c, debt: c.debt + amount };
        return updatedCust;
      }
      return c;
    });
    setCustomers(updatedCustomers);
    if (updatedCust) saveStoreSubDoc(storeId, 'customers', updatedCust);
  };

  const handleCreatePurchase = async (purchase: Purchase) => {
    try {
      const res = await processPurchaseCallable({
        storeId,
        purchaseData: purchase,
      });

      const serverPurchaseNumber = res.purchaseNumber || purchase.purchaseNumber;
      const verifiedPurchase: Purchase = {
        ...purchase,
        id: res.purchaseId || purchase.id,
        purchaseNumber: serverPurchaseNumber,
      };

      const updatedPurchases = [verifiedPurchase, ...purchases];
      setPurchases(updatedPurchases);
      localStorage.setItem(`autoparts_dz_purchases_${storeId}`, JSON.stringify(updatedPurchases));

      const updatedParts = parts.map((p) => {
        const purItem = purchase.items.find((item) => item.partId === p.id);
        if (purItem) {
          const newQty = p.stockQuantity + purItem.quantity;
          return {
            ...p,
            stockQuantity: newQty,
            purchasePrice: purItem.unitPurchasePrice,
          };
        }
        return p;
      });

      setParts(updatedParts);
      localStorage.setItem(`autoparts_dz_parts_${storeId}`, JSON.stringify(updatedParts));

      if (purchase.paidAmount > 0) {
        const cashTrans: CashTransaction = {
          id: `csh-${Date.now()}`,
          date: purchase.date,
          type: 'paiement_fournisseur',
          category: 'Achat Fournisseur',
          amount: -purchase.paidAmount,
          description: `Paiement Achat ${serverPurchaseNumber} (${purchase.supplierName})`,
          relatedDocRef: serverPurchaseNumber,
          performedBy: currentUser.name,
        };
        setCashTransactions([cashTrans, ...cashTransactions]);
      }

      if (purchase.dueAmount > 0 && purchase.supplierId) {
        setSuppliers(suppliers.map((s) => {
          if (s.id === purchase.supplierId) {
            return { ...s, debt: s.debt + purchase.dueAmount };
          }
          return s;
        }));
      }
    } catch (err: any) {
      console.error('[processPurchase] Transaction failed:', err);
      alert(`Échec de l'achat: ${err?.message || 'Transaction refusée par le serveur'}`);
    }
  };

  const handlePaySupplierDebt = (supplierId: string, amountPaid: number) => {
    const sup = suppliers.find((s) => s.id === supplierId);
    if (!sup) return;

    let updatedSup: Supplier | null = null;
    const updatedSuppliers = suppliers.map((s) => {
      if (s.id === supplierId) {
        updatedSup = { ...s, debt: Math.max(0, s.debt - amountPaid) };
        return updatedSup;
      }
      return s;
    });
    setSuppliers(updatedSuppliers);
    if (updatedSup) saveStoreSubDoc(storeId, 'suppliers', updatedSup);

    const cashTrans: CashTransaction = {
      id: `csh-${Date.now()}`,
      date: new Date().toISOString(),
      type: 'paiement_fournisseur',
      category: 'Paiement Dette Fournisseur',
      amount: -amountPaid,
      description: `Paiement de dette à ${sup.companyName}`,
      performedBy: currentUser.name,
    };
    const updatedCash = [cashTrans, ...cashTransactions];
    setCashTransactions(updatedCash);
    saveStoreSubDoc(storeId, 'cashTransactions', cashTrans);
  };

  const handleAddCategory = (cat: Category) => {
    const updated = [...categories, cat];
    setCategories(updated);
    saveStoreSubDoc(storeId, 'categories', cat);
  };

  const handleDeleteCategory = (catId: string) => {
    const updated = categories.filter((c) => c.id !== catId);
    setCategories(updated);
    deleteStoreSubDoc(storeId, 'categories', catId);
  };

  const handleAddBrand = (brand: Brand) => {
    const updated = [...brands, brand];
    setBrands(updated);
    saveStoreSubDoc(storeId, 'brands', brand);
  };

  const handleDeleteBrand = (brandId: string) => {
    const updated = brands.filter((b) => b.id !== brandId);
    setBrands(updated);
    deleteStoreSubDoc(storeId, 'brands', brandId);
  };

  const handleAddCustomer = (customer: Customer) => {
    const updated = [customer, ...customers];
    setCustomers(updated);
    saveStoreSubDoc(storeId, 'customers', customer);
  };

  const handleAddSupplier = (supplier: Supplier) => {
    const updated = [supplier, ...suppliers];
    setSuppliers(updated);
    saveStoreSubDoc(storeId, 'suppliers', supplier);
  };

  const handleAddCashTransaction = (trans: CashTransaction) => {
    const updated = [trans, ...cashTransactions];
    setCashTransactions(updated);
    saveStoreSubDoc(storeId, 'cashTransactions', trans);
  };

  const handleAddMechanic = (newMechanic: Mechanic) => {
    const updated = [newMechanic, ...mechanics];
    setMechanics(updated);
    setLocalData('autoparts_dz_mechanics', updated);
    saveStoreSubDoc(storeId, 'mechanics', newMechanic).catch(() => {});
  };

  const handleUpdateMechanic = (updatedMechanic: Mechanic) => {
    const updated = mechanics.map((m) => (m.id === updatedMechanic.id ? updatedMechanic : m));
    setMechanics(updated);
    setLocalData('autoparts_dz_mechanics', updated);
    saveStoreSubDoc(storeId, 'mechanics', updatedMechanic).catch(() => {});
  };

  const handleAddJobCard = (newJob: WorkshopJobCard) => {
    const updated = [newJob, ...jobCards];
    setJobCards(updated);
    setLocalData('autoparts_dz_job_cards', updated);
    saveStoreSubDoc(storeId, 'workshopJobCards', newJob).catch(() => {});
  };

  const handleUpdateJobCard = (updatedJob: WorkshopJobCard) => {
    const updated = jobCards.map((j) => (j.id === updatedJob.id ? updatedJob : j));
    setJobCards(updated);
    setLocalData('autoparts_dz_job_cards', updated);
    saveStoreSubDoc(storeId, 'workshopJobCards', updatedJob).catch(() => {});
  };

  const handleDeleteJobCard = (id: string) => {
    const updated = jobCards.filter((j) => j.id !== id);
    setJobCards(updated);
    setLocalData('autoparts_dz_job_cards', updated);
    deleteStoreSubDoc(storeId, 'workshopJobCards', id).catch(() => {});
  };

  if (authLoading) {
    return (
      <div className="min-h-screen bg-slate-950 text-white flex items-center justify-center">
        <div className="text-center space-y-3 animate-fade-in">
          <div className="w-12 h-12 border-4 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-sm font-medium text-slate-400">
            Chargement de Garage Manager DZ...
          </p>
        </div>
      </div>
    );
  }

  if (showSuperAdmin && isSuperAdmin) {
    return (
      <SuperAdminDashboard
        onLogout={handleLogout}
        onSwitchToApp={() => {
          try {
            localStorage.setItem('gm_dz_view_mode', 'app');
          } catch {
            // ignore
          }
          setShowSuperAdmin(false);
          setIsSuperAdmin(true);
        }}
      />
    );
  }

  if ((!firebaseUser && !isBuyerGuest) || !currentUser || !currentUser.email) {
    return (
      <AuthScreen
        onOpenSuperAdmin={() => {
          try {
            localStorage.setItem('gm_dz_view_mode', 'super_admin');
          } catch {
            // ignore
          }
          setIsSuperAdmin(true);
          setShowSuperAdmin(true);
        }}
        onSuccess={() => {
          console.log('[App] AuthScreen onSuccess triggered');
          const savedUser = getLocalData<User>(STORAGE_KEYS.CURRENT_USER, {
            id: '',
            name: '',
            email: '',
            role: 'vendeur',
          });
          if (savedUser && savedUser.email) {
            setCurrentUser(savedUser);
            // Never grant super admin from localStorage; it requires a verified Firebase session.
            setIsSuperAdmin(false);
            setShowSuperAdmin(false);
          }
        }}
      />
    );
  }

  if (isExpiredStore) {
    return <AuthScreen isExpiredMode={true} expiredStore={currentStore} />;
  }

  return (
    <div className="min-h-screen bg-[#0f172a] text-slate-100 flex flex-col font-sans selection:bg-blue-500 selection:text-white">
      <Navbar
        currentUser={currentUser}
        settings={settings}
        darkMode={darkMode}
        setDarkMode={setDarkMode}
        onOpenAuthModal={() => setIsAuthModalOpen(true)}
        onOpenSettingsModal={() => {}}
        lowStockCount={lowStockCount}
        cashBalance={cashBalance}
        searchQuery={globalSearchQuery}
        setSearchQuery={setGlobalSearchQuery}
        onNavigateToStock={() => handleTabChange('stock')}
        parts={parts}
        onLogout={handleLogout}
        currentStore={currentStore}
        isSuperAdmin={isSuperAdmin}
        onOpenSuperAdmin={() => setShowSuperAdmin(true)}
      />

      <div className="flex-1 flex overflow-hidden">
        <Sidebar
          activeTab={activeTab}
          setActiveTab={handleTabChange}
          userRole={currentUser.role}
          storeName={settings.storeName}
          currencySymbol={settings.currencySymbol}
          onCurrencyChange={handleCurrencyChange}
          onOpenSettingsModal={() => {}}
        />

        <main className="flex-1 p-6 overflow-y-auto max-w-7xl mx-auto w-full">
          {activeTab === 'dashboard' && (
            <Dashboard
              parts={parts}
              sales={sales}
              purchases={purchases}
              customers={customers}
              cashBalance={cashBalance}
              settings={settings}
              onNavigateTab={(tab) => handleTabChange(tab)}
              onOpenAddPartModal={() => {
                setEditingPart(null);
                setIsProductFormOpen(true);
              }}
            />
          )}

          {activeTab === 'pos' && (
            <POS
              parts={parts}
              customers={customers}
              currentUser={currentUser}
              settings={settings}
              onCompleteSale={handleCompleteSale}
            />
          )}

          {activeTab === 'stock' && (
            <ProductList
              parts={parts}
              categories={categories}
              brands={brands}
              settings={settings}
              searchQuery={globalSearchQuery}
              setSearchQuery={setGlobalSearchQuery}
              onOpenAddModal={() => {
                setEditingPart(null);
                setIsProductFormOpen(true);
              }}
              onOpenEditModal={(part) => {
                setEditingPart(part);
                setIsProductFormOpen(true);
              }}
              onDeletePart={handleDeletePart}
              onUpdateStockQty={handleUpdateStockQty}
              onPrintBarcode={(part) => setBarcodePrintPart(part)}
              onToggleMarketplacePublish={handleToggleMarketplacePublish}
              publishingPartId={publishingPartId}
            />
          )}

          {activeTab === 'marketplace' && (
            <Marketplace
              parts={marketplaceParts}
              categories={categories}
              brands={brands}
              settings={settings}
              onTogglePublish={handleToggleMarketplacePublish}
              userStoreId={storeId}
              isSuperAdmin={currentUser?.role === 'super_admin'}
            />
          )}

          {activeTab === 'mechanic_dashboard' && (
            <MechanicDashboard
              jobCards={jobCards}
              stockParts={parts}
              onAddJobCard={handleAddJobCard}
              onUpdateJobCard={handleUpdateJobCard}
              onDeleteJobCard={handleDeleteJobCard}
              currencySymbol={settings.currencySymbol}
              storeName={settings.storeName}
            />
          )}

          {activeTab === 'mechanics' && (
            <MechanicsDirectory
              mechanics={mechanics}
              onAddMechanic={handleAddMechanic}
              onUpdateMechanic={handleUpdateMechanic}
              currencySymbol={settings.currencySymbol}
            />
          )}

          {activeTab === 'categories' && (
            <CategoriesBrands
              categories={categories}
              brands={brands}
              onAddCategory={handleAddCategory}
              onDeleteCategory={handleDeleteCategory}
              onAddBrand={handleAddBrand}
              onDeleteBrand={handleDeleteBrand}
            />
          )}

          {activeTab === 'sales' && (
            <SalesHistory
              sales={sales}
              settings={settings}
              onSettleDebt={(saleId, paidMore) => {
                const sale = sales.find((s) => s.id === saleId);
                if (sale && sale.customerId) {
                  handleSettleCustomerDebt(sale.customerId, paidMore);
                }
              }}
              onProcessReturn={(sale, pId, q, r) => {
                const partId = pId || prompt("Entrez l'ID de la pièce auto à retourner :");
                const qty = q !== undefined && !isNaN(q) ? q : Number(prompt("Quantité à retourner :"));
                const reason = r || prompt("Motif du retour :") || "Non spécifié";
                if (partId && qty) handleProcessReturn(sale, partId, qty, reason);
              }}
            />
          )}

          {activeTab === 'purchases' && (
            <PurchaseHistory
              purchases={purchases}
              suppliers={suppliers}
              parts={parts}
              currentUser={currentUser}
              settings={settings}
              onCreatePurchase={handleCreatePurchase}
            />
          )}

          {activeTab === 'customers' && (
            <Customers
              customers={customers}
              settings={settings}
              onAddCustomer={handleAddCustomer}
              onSettleCustomerDebt={handleSettleCustomerDebt}
              onAddCustomerDebt={handleAddCustomerDebt}
            />
          )}

          {activeTab === 'suppliers' && (
            <Suppliers
              suppliers={suppliers}
              settings={settings}
              onAddSupplier={handleAddSupplier}
              onPaySupplierDebt={handlePaySupplierDebt}
            />
          )}

          {activeTab === 'cash' && (
            <CashRegister
              transactions={cashTransactions}
              cashBalance={cashBalance}
              settings={settings}
              currentUser={currentUser}
              onAddTransaction={handleAddCashTransaction}
            />
          )}

          {activeTab === 'movements' && (
            <StockMovements movements={movements} />
          )}

          {activeTab === 'barcodes' && (
            <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
              <h2 className="text-xl font-bold">Impression de Codes-barres par Lots</h2>
              <p className="text-xs text-slate-500">
                Sélectionnez n'importe quelle pièce dans la liste du stock et cliquez sur le bouton Code-barres pour ouvrir la planche d'étiquettes imprimable.
              </p>
              <button
                onClick={() => setActiveTab('stock')}
                className="px-4 py-2 bg-cyan-600 text-white font-bold text-xs rounded-xl"
              >
                Aller au Stock
              </button>
            </div>
          )}

          {activeTab === 'reports' && (
            <ReportsStats
              sales={sales}
              purchases={purchases}
              parts={parts}
              settings={settings}
            />
          )}
        </main>
      </div>

      <LoginModal
        isOpen={isAuthModalOpen}
        onClose={() => setIsAuthModalOpen(false)}
        currentUser={currentUser}
        currentStore={currentStore}
        onSelectRole={async (newRole) => {
          if (currentStore?.id) {
            await updateStoreRoleInDB(currentStore.id, newRole);
            setCurrentStore((prev) => (prev ? { ...prev, role: newRole } : prev));
          }
          const updatedUser = { ...currentUser, role: newRole };
          setCurrentUser(updatedUser);
          setLocalData(STORAGE_KEYS.CURRENT_USER, updatedUser);
        }}
        onLogout={handleLogout}
      />

      <ProductFormModal
        isOpen={isProductFormOpen}
        onClose={() => setIsProductFormOpen(false)}
        onSave={handleSavePart}
        editingPart={editingPart}
        categories={categories}
        brands={brands}
      />

      <BarcodePrintModal
        isOpen={Boolean(barcodePrintPart)}
        onClose={() => setBarcodePrintPart(null)}
        part={barcodePrintPart}
        settings={settings}
      />
    </div>
  );
}
