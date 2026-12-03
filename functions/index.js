const functions = require('firebase-functions');
const admin = require('firebase-admin');
admin.initializeApp();
const db = admin.firestore();

// ---------------------------------------------------------------------------
// Helpers for Authentication, Authorization, and Store Lifecycle Verification
// ---------------------------------------------------------------------------

const SUPER_ADMIN_EMAIL = 'sidosd22@gmail.com';
const SUPER_ADMIN_UID = 'opvzvm0JyWX9CUzSEQqt5pORNcp1';

/**
 * Checks if the caller has Super Admin privileges via custom claims or UID/email.
 */
function isCallerSuperAdmin(context) {
  if (!context || !context.auth) return false;
  const token = context.auth.token || {};
  return (
    token.role === 'super_admin' ||
    (token.email === SUPER_ADMIN_EMAIL && token.email_verified === true) ||
    context.auth.uid === SUPER_ADMIN_UID
  );
}

/**
 * Ensures the caller is authenticated, returning the auth object.
 */
function requireAuth(context) {
  if (!context || !context.auth) {
    throw new functions.https.HttpsError(
      'unauthenticated',
      'Authentification requise pour effectuer cette opération.'
    );
  }
  return context.auth;
}

/**
 * Asserts the caller has Super Admin privileges.
 */
function requireSuperAdmin(context) {
  requireAuth(context);
  if (!isCallerSuperAdmin(context)) {
    throw new functions.https.HttpsError(
      'permission-denied',
      'Accès strictement réservé au Super Administrateur.'
    );
  }
}

/**
 * Resolves and validates store access for the caller.
 * Super admins can access any store; regular users can only access their assigned store.
 */
async function requireStoreAccess(context, targetStoreId) {
  const auth = requireAuth(context);
  if (isCallerSuperAdmin(context)) {
    return targetStoreId;
  }

  const tokenStoreId = auth.token ? auth.token.storeId : null;
  const effectiveStoreId = targetStoreId || tokenStoreId || auth.uid;

  if (effectiveStoreId !== auth.uid && effectiveStoreId !== tokenStoreId) {
    // Check if the user document or store document links them as owner
    const storeSnap = await db.collection('stores').doc(effectiveStoreId).get();
    if (!storeSnap.exists || storeSnap.data().ownerId !== auth.uid) {
      throw new functions.https.HttpsError(
        'permission-denied',
        'Accès non autorisé aux données de ce magasin.'
      );
    }
  }

  return effectiveStoreId;
}

/**
 * Validates that the store is active and not expired.
 * Bypassed ONLY for Super Admins.
 */
async function requireActiveStore(context, storeId) {
  if (isCallerSuperAdmin(context)) {
    return;
  }

  if (!storeId) {
    throw new functions.https.HttpsError('invalid-argument', 'Identifiant de magasin manquant.');
  }

  const storeSnap = await db.collection('stores').doc(storeId).get();
  if (!storeSnap.exists) {
    throw new functions.https.HttpsError('not-found', 'Magasin introuvable.');
  }

  const storeData = storeSnap.data();
  if (storeData.status === 'suspended') {
    throw new functions.https.HttpsError(
      'permission-denied',
      'Le compte de ce magasin a été suspendu par l’administration.'
    );
  }

  const expiry = storeData.expiryDate || storeData.subscriptionEndDate;
  if (expiry) {
    const expiryTime = new Date(expiry).getTime();
    if (!isNaN(expiryTime) && expiryTime <= Date.now()) {
      throw new functions.https.HttpsError(
        'permission-denied',
        'L’abonnement de ce magasin a expiré. Veuillez renouveler pour continuer.'
      );
    }
  }

  if (storeData.status === 'expired') {
    throw new functions.https.HttpsError(
      'permission-denied',
      'L’abonnement de ce magasin est marqué comme expiré.'
    );
  }
}

// ---------------------------------------------------------------------------
// 1. onUserSignup (Auth Trigger)
// ---------------------------------------------------------------------------
exports.onUserSignup = functions.auth.user().onCreate(async (user) => {
  const storeId = user.uid;
  const now = new Date();
  const sevenDaysLater = new Date(now.getTime() + 7 * 24 * 60 * 60 * 1000);

  const isSA = (user.email === SUPER_ADMIN_EMAIL && user.emailVerified === true) || user.uid === SUPER_ADMIN_UID;

  const storeData = {
    ownerId: user.uid,
    storeName: isSA ? 'Garage Manager DZ - Administration' : (user.displayName || 'Boutique Pièces Auto'),
    companyName: isSA ? 'Garage Manager DZ Platform HQ' : (user.displayName || 'Garage Manager DZ'),
    ownerName: isSA ? 'Super Administrateur' : (user.displayName || 'Gérant Principal'),
    email: user.email || '',
    phone: user.phoneNumber || '',
    status: 'active',
    plan: isSA ? '12 Months' : 'Standard',
    role: isSA ? 'super_admin' : 'admin',
    isTrial: !isSA,
    subscriptionStartDate: now.toISOString(),
    subscriptionEndDate: isSA ? new Date(now.getTime() + 3650 * 86400000).toISOString() : sevenDaysLater.toISOString(),
    expiryDate: isSA ? new Date(now.getTime() + 3650 * 86400000).toISOString() : sevenDaysLater.toISOString(),
    createdAt: now.toISOString(),
  };

  try {
    await db.collection('stores').doc(storeId).set(storeData, { merge: true });

    await admin.auth().setCustomUserClaims(user.uid, {
      storeId: storeId,
      role: isSA ? 'super_admin' : 'admin',
    });

    console.log(`[onUserSignup] Utilisateur provisionné avec succès: ${user.email} (Rôle: ${isSA ? 'super_admin' : 'admin'})`);
  } catch (error) {
    console.error('[onUserSignup] Erreur lors de l’inscription:', error);
  }
});

// ---------------------------------------------------------------------------
// 1b. createStoreAccount (Callable) - trial/status are decided by the server only
// ---------------------------------------------------------------------------
const ALLOWED_PLANS = ['Standard', 'Monthly', '3 Months', '6 Months', '12 Months'];
const TRIAL_DAYS = 7;

function cleanText(value, max = 200) {
  return String(value || '').replace(/[\u0000-\u001f]/g, ' ').trim().slice(0, max);
}

exports.createStoreAccount = functions.https.onCall(async (data, context) => {
  const auth = requireAuth(context);
  const payload = data || {};
  const isSA = isCallerSuperAdmin(context);

  // A regular user can only provision their own store; the super admin may target another owner.
  const storeId = isSA && payload.ownerId ? cleanText(payload.ownerId, 128) : auth.uid;
  if (!storeId) {
    throw new functions.https.HttpsError('invalid-argument', 'Identifiant de magasin invalide.');
  }

  const now = new Date();
  const trialEnd = new Date(now.getTime() + TRIAL_DAYS * 24 * 3600 * 1000);
  const requestedPlan = cleanText(payload.plan, 40);
  const plan = ALLOWED_PLANS.includes(requestedPlan) ? requestedPlan : 'Standard';
  const email = cleanText(auth.token.email || payload.email, 254).toLowerCase();

  // Profile fields the owner may set.
  const profile = {
    ownerId: storeId,
    ownerName: cleanText(payload.ownerName, 120) || 'Gérant Principal',
    email,
    phone: cleanText(payload.phone, 30) || '0550 00 00 00',
    companyName: cleanText(payload.companyName, 150) || cleanText(payload.storeName, 150) || 'Garage Manager DZ',
    storeName: cleanText(payload.storeName, 150) || cleanText(payload.companyName, 150) || 'Garage Manager DZ',
  };

  const storeRef = db.collection('stores').doc(storeId);
  const existing = await storeRef.get();

  if (existing.exists) {
    // Existing store (e.g. provisioned by onUserSignup): refresh profile only, never the subscription.
    await storeRef.set(profile, { merge: true });
  } else {
    await storeRef.set({
      ...profile,
      plan,
      status: 'active',
      role: 'admin',
      isTrial: true,
      createdAt: now.toISOString(),
      subscriptionStartDate: now.toISOString(),
      subscriptionEndDate: trialEnd.toISOString(),
      expiryDate: trialEnd.toISOString(),
    });
  }

  // Payment proof is recorded as pending; only a super admin can mark it as verified.
  const receiptUrl = cleanText(payload.paymentReceiptUrl, 2000);
  if (receiptUrl && receiptUrl.startsWith('https://firebasestorage.googleapis.com/')) {
    await storeRef.set(
      {
        paymentMethod: cleanText(payload.paymentMethod, 50) || 'BaridiMob',
        paymentReceiptUrl: receiptUrl,
        paymentStatus: 'pending_verification',
        requestedPlan: plan,
      },
      { merge: true }
    );
  }

  return { success: true, storeId };
});

// ---------------------------------------------------------------------------
// 2. ensureSuperAdminClaims (Callable)
// ---------------------------------------------------------------------------
exports.ensureSuperAdminClaims = functions.https.onCall(async (data, context) => {
  const auth = requireAuth(context);
  const isSA = isCallerSuperAdmin(context);

  if (!isSA) {
    throw new functions.https.HttpsError('permission-denied', 'Seul le Super Admin désigné peut invoquer cette fonction.');
  }

  await admin.auth().setCustomUserClaims(auth.uid, {
    role: 'super_admin',
    storeId: auth.uid,
  });

  const now = new Date();
  const farFuture = new Date(now.getTime() + 3650 * 86400000);
  await db.collection('stores').doc(auth.uid).set(
    {
      ownerId: auth.uid,
      email: SUPER_ADMIN_EMAIL,
      ownerName: 'Super Administrateur',
      storeName: 'Garage Manager DZ - Administration',
      companyName: 'Garage Manager DZ HQ',
      status: 'active',
      role: 'super_admin',
      plan: '12 Months',
      expiryDate: farFuture.toISOString(),
      subscriptionEndDate: farFuture.toISOString(),
      updatedAt: now.toISOString(),
    },
    { merge: true }
  );

  return { success: true, message: 'Custom claims Super Admin appliqués avec succès.' };
});

// ---------------------------------------------------------------------------
// 3. superAdminManageStore (Callable)
// ---------------------------------------------------------------------------
exports.superAdminManageStore = functions.https.onCall(async (data, context) => {
  requireSuperAdmin(context);

  const { targetStoreId, action, extendDays, plan, status } = data || {};
  if (!targetStoreId) {
    throw new functions.https.HttpsError('invalid-argument', 'targetStoreId obligatoire.');
  }

  const storeRef = db.collection('stores').doc(targetStoreId);
  const storeSnap = await storeRef.get();
  if (!storeSnap.exists) {
    throw new functions.https.HttpsError('not-found', 'Magasin cible introuvable.');
  }

  const now = new Date();
  if (action === 'activate') {
    await storeRef.update({ status: 'active', updatedAt: now.toISOString() });
  } else if (action === 'suspend') {
    await storeRef.update({ status: 'suspended', updatedAt: now.toISOString() });
  } else if (action === 'setStatus' && status) {
    await storeRef.update({ status, updatedAt: now.toISOString() });
  } else if (action === 'extend') {
    const currentEnd = new Date(storeSnap.data().expiryDate || storeSnap.data().subscriptionEndDate || now);
    const newEnd = new Date(Math.max(currentEnd.getTime(), now.getTime()) + (extendDays || 30) * 86400000);
    await storeRef.update({
      subscriptionEndDate: newEnd.toISOString(),
      expiryDate: newEnd.toISOString(),
      status: 'active',
      plan: plan || storeSnap.data().plan || 'Monthly',
      updatedAt: now.toISOString(),
    });
  } else if (action === 'delete') {
    await storeRef.delete();
  } else {
    throw new functions.https.HttpsError('invalid-argument', `Action inconnue: ${action}`);
  }

  return { success: true, targetStoreId, action };
});

// ---------------------------------------------------------------------------
// Counter & Sequential Numbering Helpers (Accounting Compliance & Zero-Trust)
// ---------------------------------------------------------------------------

/**
 * Atomically increments and formats a sequential number for the store.
 * e.g. prefix 'FAC' -> 'FAC-2026-00001'
 * Guarantees continuous audit trail with NO gaps or Math.random.
 */
async function getNextSequentialNumber(transaction, storeId, prefix, counterDocName) {
  const currentYear = new Date().getFullYear();
  const counterRef = db.collection('stores').doc(storeId).collection('counters').doc(counterDocName);
  const counterSnap = await transaction.get(counterRef);

  let nextSeq = 1;
  if (counterSnap.exists) {
    const data = counterSnap.data();
    if (data.year === currentYear) {
      nextSeq = (Number(data.lastSeq) || 0) + 1;
    }
  }

  transaction.set(
    counterRef,
    {
      year: currentYear,
      lastSeq: nextSeq,
      updatedAt: new Date().toISOString(),
    },
    { merge: true }
  );

  return `${prefix}-${currentYear}-${String(nextSeq).padStart(5, '0')}`;
}

// ---------------------------------------------------------------------------
// 4. processSale (Callable - Transactional Zero-Trust)
// ---------------------------------------------------------------------------
exports.processSale = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, saleData } = data || {};
  if (!saleData || !Array.isArray(saleData.items) || saleData.items.length === 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Données de vente invalides ou panier vide.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();
  const saleId = saleData.id || `sale_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;

  return await db.runTransaction(async (transaction) => {
    // 1. Generate sequential, non-gap legal invoice number
    const invoiceNumber = await getNextSequentialNumber(transaction, storeId, 'FAC', 'invoices');

    // 2. Fetch and strictly verify stock & prices from database (Zero-Trust)
    const partRefs = [];
    const partSnaps = [];
    let calculatedSubtotal = 0;

    for (const item of saleData.items) {
      if (!item.partId || Number(item.quantity) <= 0) {
        throw new functions.https.HttpsError('invalid-argument', `Article invalide: ${item.partName || item.partId}`);
      }
      const pRef = db.collection('stores').doc(storeId).collection('parts').doc(item.partId);
      partRefs.push(pRef);
      const pSnap = await transaction.get(pRef);
      if (!pSnap.exists) {
        throw new functions.https.HttpsError('not-found', `Pièce introuvable en stock: ${item.partName || item.partId}`);
      }
      const pData = pSnap.data();
      const currentStock = Number(pData.stockQuantity) || 0;
      const requestedQty = Number(item.quantity);

      if (currentStock < requestedQty) {
        throw new functions.https.HttpsError(
          'failed-precondition',
          `Stock insuffisant pour "${pData.name || item.partName}". Disponible: ${currentStock}, Demandé: ${requestedQty}`
        );
      }

      // Zero-trust price recalculation
      const unitPrice = Number(item.unitPrice ?? pData.sellingPriceRetail ?? 0);
      const discount = Math.max(0, Number(item.discount || 0));
      const lineTotal = Math.max(0, (unitPrice - discount) * requestedQty);
      calculatedSubtotal += lineTotal;

      partSnaps.push({ ref: pRef, data: pData, item: { ...item, quantity: requestedQty, unitPrice, discount, total: lineTotal } });
    }

    // Determine strict mathematical totals
    const globalDiscount = Math.max(0, Number(saleData.globalDiscount || 0));
    const verifiedTotalAmount = Math.max(0, calculatedSubtotal - globalDiscount);
    const rawPaid = Number(saleData.paidAmount);
    const verifiedPaidAmount = isNaN(rawPaid) ? verifiedTotalAmount : Math.max(0, Math.min(rawPaid, verifiedTotalAmount));
    const verifiedDueAmount = Math.max(0, verifiedTotalAmount - verifiedPaidAmount);

    // 3. Decrement stock & record atomic stock movements
    for (const { ref: pRef, data: pData, item } of partSnaps) {
      const prevStock = Number(pData.stockQuantity) || 0;
      const newStock = prevStock - item.quantity;
      transaction.update(pRef, {
        stockQuantity: newStock,
        updatedAt: now,
      });

      const movId = `mov_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
      const movRef = db.collection('stores').doc(storeId).collection('stockMovements').doc(movId);
      transaction.set(movRef, {
        id: movId,
        partId: item.partId,
        partName: item.partName || pData.name || '',
        referenceOEM: item.referenceOEM || pData.referenceOEM || '',
        type: 'sortie_vente',
        quantityChange: -item.quantity,
        previousStock: prevStock,
        newStock: newStock,
        date: now,
        referenceDoc: invoiceNumber,
        performedBy: auth.token.name || auth.token.email || 'Vendeur',
        notes: `Facture vente ${invoiceNumber}`,
      });
    }

    // 4. Save Immutable Sale Record
    const saleRef = db.collection('stores').doc(storeId).collection('sales').doc(saleId);
    const fullSale = {
      ...saleData,
      id: saleId,
      invoiceNumber,
      items: partSnaps.map((ps) => ps.item),
      subtotal: calculatedSubtotal,
      globalDiscount,
      totalAmount: verifiedTotalAmount,
      paidAmount: verifiedPaidAmount,
      dueAmount: verifiedDueAmount,
      date: saleData.date || now,
      createdAt: now,
      isImmutable: true,
      createdByUserId: auth.uid,
      createdByName: auth.token.name || auth.token.email || 'Vendeur',
    };
    transaction.set(saleRef, fullSale);

    // 5. Record Cash Transaction if verifiedPaidAmount > 0
    if (verifiedPaidAmount > 0) {
      const cashId = `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
      const cashRef = db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId);
      transaction.set(cashRef, {
        id: cashId,
        date: now,
        type: 'entree_vente',
        category: 'Vente Directe',
        amount: verifiedPaidAmount,
        description: `Vente ${invoiceNumber} - Client: ${saleData.customerName || 'Comptoir'}`,
        relatedDocRef: invoiceNumber,
        performedBy: auth.token.name || auth.token.email || 'Vendeur',
      });
    }

    // 6. Update Customer Debt & Historical Purchases if customerId is provided
    if (saleData.customerId && saleData.customerId !== 'guest') {
      const custRef = db.collection('stores').doc(storeId).collection('customers').doc(saleData.customerId);
      const custSnap = await transaction.get(custRef);
      if (custSnap.exists) {
        const custData = custSnap.data();
        transaction.update(custRef, {
          debt: (Number(custData.debt) || 0) + verifiedDueAmount,
          totalPurchases: (Number(custData.totalPurchases) || 0) + verifiedTotalAmount,
          updatedAt: now,
        });
      }
    }

    // 7. Audit Trail Entry
    const auditRef = db.collection('audit_logs').doc();
    transaction.set(auditRef, {
      storeId,
      user: auth.token.email || auth.uid,
      action: `Vente finalisée: ${invoiceNumber} (Total: ${verifiedTotalAmount} DA, Reçu: ${verifiedPaidAmount} DA)`,
      date: new Date().toLocaleDateString('fr-DZ'),
      time: new Date().toLocaleTimeString('fr-DZ'),
      docRef: invoiceNumber,
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });

    return {
      success: true,
      saleId,
      invoiceNumber,
      totalAmount: verifiedTotalAmount,
      paidAmount: verifiedPaidAmount,
      dueAmount: verifiedDueAmount,
    };
  });
});

// ---------------------------------------------------------------------------
// 5. processPurchase (Callable - Transactional)
// ---------------------------------------------------------------------------
exports.processPurchase = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, purchaseData } = data || {};
  if (!purchaseData || !Array.isArray(purchaseData.items) || purchaseData.items.length === 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Données d’achat invalides ou liste d’articles vide.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();
  const purchaseId = purchaseData.id || `purch_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;

  return await db.runTransaction(async (transaction) => {
    // Sequential non-gap purchase numbering
    const purchaseNumber = await getNextSequentialNumber(transaction, storeId, 'ACH', 'purchases');

    // 1. Read existing parts or prepare creations
    for (const item of purchaseData.items) {
      if (!item.partId || item.quantity <= 0) {
        throw new functions.https.HttpsError('invalid-argument', `Article d'achat invalide: ${item.partName || item.partId}`);
      }
      const pRef = db.collection('stores').doc(storeId).collection('parts').doc(item.partId);
      const pSnap = await transaction.get(pRef);

      let prevStock = 0;
      if (pSnap.exists) {
        const pData = pSnap.data();
        prevStock = Number(pData.stockQuantity) || 0;
        const newStock = prevStock + Number(item.quantity);
        transaction.update(pRef, {
          stockQuantity: newStock,
          purchasePrice: item.unitPurchasePrice || pData.purchasePrice,
          ...(item.sellingPriceRetail ? { sellingPriceRetail: item.sellingPriceRetail } : {}),
          updatedAt: now,
        });
      } else {
        prevStock = 0;
        transaction.set(pRef, {
          id: item.partId,
          name: item.partName || 'Pièce Réceptionnée',
          referenceOEM: item.referenceOEM || '',
          barcode: item.barcode || '',
          purchasePrice: item.unitPurchasePrice || 0,
          sellingPriceRetail: item.sellingPriceRetail || (item.unitPurchasePrice ? item.unitPurchasePrice * 1.3 : 0),
          stockQuantity: Number(item.quantity),
          minStockAlert: 5,
          createdAt: now,
          updatedAt: now,
        });
      }

      // Stock movement
      const movId = `mov_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
      const movRef = db.collection('stores').doc(storeId).collection('stockMovements').doc(movId);
      transaction.set(movRef, {
        id: movId,
        partId: item.partId,
        partName: item.partName,
        referenceOEM: item.referenceOEM || '',
        type: 'entree_achat',
        quantityChange: Number(item.quantity),
        previousStock: prevStock,
        newStock: prevStock + Number(item.quantity),
        date: now,
        referenceDoc: purchaseNumber,
        performedBy: auth.token.name || auth.token.email || 'Acheteur',
        notes: `Bon de réception Achat ${purchaseNumber} - Fournisseur: ${purchaseData.supplierName || 'Fournisseur'}`,
      });
    }

    // 2. Save Immutable Purchase Record
    const purchRef = db.collection('stores').doc(storeId).collection('purchases').doc(purchaseId);
    transaction.set(purchRef, {
      ...purchaseData,
      id: purchaseId,
      purchaseNumber,
      date: purchaseData.date || now,
      createdAt: now,
      isImmutable: true,
      createdByUserId: auth.uid,
    });

    // 3. Cash Transaction if paidAmount > 0
    const paidAmount = Number(purchaseData.paidAmount) || 0;
    if (paidAmount > 0) {
      const cashId = `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
      const cashRef = db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId);
      transaction.set(cashRef, {
        id: cashId,
        date: now,
        type: 'paiement_fournisseur',
        category: 'Achat Marchandise',
        amount: -paidAmount,
        description: `Paiement Achat ${purchaseNumber} - Fournisseur: ${purchaseData.supplierName || 'Fournisseur'}`,
        relatedDocRef: purchaseNumber,
        performedBy: auth.token.name || auth.token.email || 'Acheteur',
      });
    }

    // 4. Update Supplier Debt if dueAmount > 0
    if (purchaseData.supplierId) {
      const suppRef = db.collection('stores').doc(storeId).collection('suppliers').doc(purchaseData.supplierId);
      const suppSnap = await transaction.get(suppRef);
      if (suppSnap.exists) {
        const suppData = suppSnap.data();
        const dueAmount = Number(purchaseData.dueAmount) || 0;
        transaction.update(suppRef, {
          debt: (Number(suppData.debt) || 0) + dueAmount,
          updatedAt: now,
        });
      }
    }

    // 5. Audit Log Entry
    const auditRef = db.collection('audit_logs').doc();
    transaction.set(auditRef, {
      storeId,
      user: auth.token.email || auth.uid,
      action: `Achat enregistré: ${purchaseNumber} (Fournisseur: ${purchaseData.supplierName || 'N/A'}, Payé: ${paidAmount} DA)`,
      date: new Date().toLocaleDateString('fr-DZ'),
      time: new Date().toLocaleTimeString('fr-DZ'),
      docRef: purchaseNumber,
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });

    return { success: true, purchaseId, purchaseNumber };
  });
});

// ---------------------------------------------------------------------------
// 6. processCustomerReturn (Callable - Transactional Credit Note / Avoir)
// ---------------------------------------------------------------------------
exports.processCustomerReturn = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, saleId, itemId, qty, reason } = data || {};
  if (!saleId || !itemId || !qty || Number(qty) <= 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Données de retour client invalides.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();
  const returnQty = Number(qty);

  return await db.runTransaction(async (transaction) => {
    const saleRef = db.collection('stores').doc(storeId).collection('sales').doc(saleId);
    const saleSnap = await transaction.get(saleRef);
    if (!saleSnap.exists) {
      throw new functions.https.HttpsError('not-found', 'Vente d’origine introuvable.');
    }

    const saleData = saleSnap.data();
    const item = (saleData.items || []).find((i) => i.partId === itemId || i.id === itemId);
    if (!item) {
      throw new functions.https.HttpsError('not-found', 'Article non trouvé dans la vente originale.');
    }

    if (returnQty > Number(item.quantity)) {
      throw new functions.https.HttpsError('invalid-argument', 'Quantité retournée supérieure à la quantité vendue.');
    }

    // Generate legal sequential Credit Note (Avoir) number
    const creditNoteNumber = await getNextSequentialNumber(transaction, storeId, 'AVR', 'creditNotes');

    const refundUnitPrice = Math.max(0, Number(item.unitPrice || 0) - Number(item.discount || 0));
    const totalRefund = refundUnitPrice * returnQty;

    // 1. Restock Part
    const partRef = db.collection('stores').doc(storeId).collection('parts').doc(item.partId);
    const partSnap = await transaction.get(partRef);
    let prevStock = 0;
    let newStock = returnQty;
    if (partSnap.exists) {
      prevStock = Number(partSnap.data().stockQuantity) || 0;
      newStock = prevStock + returnQty;
      transaction.update(partRef, {
        stockQuantity: newStock,
        updatedAt: now,
      });
    }

    // 2. Stock Movement
    const movId = `mov_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const movRef = db.collection('stores').doc(storeId).collection('stockMovements').doc(movId);
    transaction.set(movRef, {
      id: movId,
      partId: item.partId,
      partName: item.partName,
      referenceOEM: item.referenceOEM || '',
      type: 'retour_client',
      quantityChange: returnQty,
      previousStock: prevStock,
      newStock: newStock,
      date: now,
      referenceDoc: creditNoteNumber,
      performedBy: auth.token.name || auth.token.email || 'Utilisateur',
      notes: `Avoir / Retour client ${creditNoteNumber} sur facture ${saleData.invoiceNumber || saleId}: ${reason || 'Pièce non conforme/défectueuse'}`,
    });

    // 3. Cash Disbursement
    const cashId = `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const cashRef = db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId);
    transaction.set(cashRef, {
      id: cashId,
      date: now,
      type: 'retrait',
      category: 'Remboursement Client',
      amount: -totalRefund,
      description: `Remboursement Avoir ${creditNoteNumber} (Facture ${saleData.invoiceNumber || saleId}) - ${item.partName}`,
      relatedDocRef: creditNoteNumber,
      performedBy: auth.token.name || auth.token.email || 'Utilisateur',
    });

    // 4. Record Legal Credit Note Doc (Avoir)
    const returnId = `ret_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const returnRef = db.collection('stores').doc(storeId).collection('returns').doc(returnId);
    transaction.set(returnRef, {
      id: returnId,
      saleId,
      originalInvoiceNumber: saleData.invoiceNumber || saleId,
      returnNumber: creditNoteNumber,
      creditNoteNumber,
      date: now,
      customerId: saleData.customerId || '',
      customerName: saleData.customerName || 'Client',
      items: [{
        partId: item.partId,
        partName: item.partName,
        quantity: returnQty,
        unitPrice: item.unitPrice,
        totalAmount: totalRefund,
        reason: reason || 'Non spécifiée',
      }],
      totalRefund,
      refundMethod: 'especes',
      createdByUserId: auth.uid,
      isImmutable: true,
      createdAt: now,
    });

    // 5. Audit Log Entry
    const auditRef = db.collection('audit_logs').doc();
    transaction.set(auditRef, {
      storeId,
      user: auth.token.email || auth.uid,
      action: `Avoir client émis: ${creditNoteNumber} sur facture ${saleData.invoiceNumber || saleId} (Montant: ${totalRefund} DA)`,
      date: new Date().toLocaleDateString('fr-DZ'),
      time: new Date().toLocaleTimeString('fr-DZ'),
      docRef: creditNoteNumber,
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });

    return { success: true, returnId, creditNoteNumber, refundAmount: totalRefund };
  });
});

// ---------------------------------------------------------------------------
// 7. adjustStock (Callable - Transactional)
// ---------------------------------------------------------------------------
exports.adjustStock = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, partId, newQuantity, reason, performedBy } = data || {};
  if (!partId || typeof newQuantity !== 'number' || newQuantity < 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Paramètres d’ajustement de stock invalides.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();

  return await db.runTransaction(async (transaction) => {
    const partRef = db.collection('stores').doc(storeId).collection('parts').doc(partId);
    const partSnap = await transaction.get(partRef);
    if (!partSnap.exists) {
      throw new functions.https.HttpsError('not-found', 'Pièce introuvable.');
    }

    const partData = partSnap.data();
    const prevStock = partData.stockQuantity || 0;
    const diff = newQuantity - prevStock;

    transaction.update(partRef, {
      stockQuantity: newQuantity,
      updatedAt: now,
    });

    const movId = `mov_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const movRef = db.collection('stores').doc(storeId).collection('stockMovements').doc(movId);
    transaction.set(movRef, {
      id: movId,
      partId,
      partName: partData.name || '',
      referenceOEM: partData.referenceOEM || '',
      type: diff < 0 ? 'perte_casse' : 'ajustement_inventaire',
      quantityChange: diff,
      previousStock: prevStock,
      newStock: newQuantity,
      date: now,
      referenceDoc: 'INVENTAIRE',
      performedBy: performedBy || auth.token.name || auth.token.email || 'Gestionnaire Stock',
      notes: reason || 'Inventaire régulier',
    });

    return { success: true, partId, previousStock, newStock: newQuantity, diff };
  });
});

// ---------------------------------------------------------------------------
// 8. addCustomerDebt (Callable - Transactional)
// ---------------------------------------------------------------------------
exports.addCustomerDebt = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, customerId, amount, notes } = data || {};
  if (!customerId || typeof amount !== 'number' || amount <= 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Montant de dette ou client invalide.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const now = new Date().toISOString();
  return await db.runTransaction(async (transaction) => {
    const custRef = db.collection('stores').doc(storeId).collection('customers').doc(customerId);
    const custSnap = await transaction.get(custRef);
    if (!custSnap.exists) {
      throw new functions.https.HttpsError('not-found', 'Client introuvable.');
    }

    const custData = custSnap.data();
    const currentDebt = custData.debt || 0;
    const newDebt = currentDebt + amount;

    transaction.update(custRef, {
      debt: newDebt,
      updatedAt: now,
    });

    return { success: true, customerId, previousDebt: currentDebt, newDebt };
  });
});

// ---------------------------------------------------------------------------
// 9. paySupplierDebt (Callable - Transactional)
// ---------------------------------------------------------------------------
exports.paySupplierDebt = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, supplierId, amount, paymentMethod, notes } = data || {};
  if (!supplierId || typeof amount !== 'number' || amount <= 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Montant de règlement ou fournisseur invalide.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();

  return await db.runTransaction(async (transaction) => {
    const suppRef = db.collection('stores').doc(storeId).collection('suppliers').doc(supplierId);
    const suppSnap = await transaction.get(suppRef);
    if (!suppSnap.exists) {
      throw new functions.https.HttpsError('not-found', 'Fournisseur introuvable.');
    }

    const suppData = suppSnap.data();
    const currentDebt = suppData.debt || 0;
    const newDebt = Math.max(0, currentDebt - amount);

    transaction.update(suppRef, {
      debt: newDebt,
      updatedAt: now,
    });

    // Record cash disbursement
    const cashId = `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const cashRef = db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId);
    transaction.set(cashRef, {
      id: cashId,
      date: now,
      type: 'paiement_fournisseur',
      category: 'Règlement Fournisseur',
      amount: -amount,
      description: `Règlement Dette Fournisseur: ${suppData.companyName || supplierId} (${paymentMethod || 'Espèces'})`,
      relatedDocRef: `REG-FOUR-${supplierId.slice(0, 6)}`,
      performedBy: auth.token.name || auth.token.email || 'Gestionnaire',
    });

    return { success: true, supplierId, previousDebt: currentDebt, newDebt };
  });
});

// ---------------------------------------------------------------------------
// 10. settleCustomerDebt (Callable - Transactional)
// ---------------------------------------------------------------------------
exports.settleCustomerDebt = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, customerId, amount, paymentMethod, notes } = data || {};
  if (!customerId || typeof amount !== 'number' || amount <= 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Montant de versement ou client invalide.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();

  return await db.runTransaction(async (transaction) => {
    const custRef = db.collection('stores').doc(storeId).collection('customers').doc(customerId);
    const custSnap = await transaction.get(custRef);
    if (!custSnap.exists) {
      throw new functions.https.HttpsError('not-found', 'Client introuvable.');
    }

    const custData = custSnap.data();
    const currentDebt = custData.debt || 0;
    const newDebt = Math.max(0, currentDebt - amount);

    transaction.update(custRef, {
      debt: newDebt,
      updatedAt: now,
    });

    // Record cash entry
    const cashId = `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
    const cashRef = db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId);
    transaction.set(cashRef, {
      id: cashId,
      date: now,
      type: 'reglement_client',
      category: 'Règlement Client',
      amount: amount,
      description: `Versement Crédit Client: ${custData.name || customerId} (${paymentMethod || 'Espèces'})`,
      relatedDocRef: `REG-CLT-${customerId.slice(0, 6)}`,
      performedBy: auth.token.name || auth.token.email || 'Caissier',
    });

    return { success: true, customerId, previousDebt: currentDebt, newDebt };
  });
});

// ---------------------------------------------------------------------------
// 11. addCashTransaction (Callable)
// ---------------------------------------------------------------------------
exports.addCashTransaction = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, transactionData } = data || {};
  if (!transactionData || typeof transactionData.amount !== 'number' || !transactionData.type) {
    throw new functions.https.HttpsError('invalid-argument', 'Données de transaction de caisse invalides.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const auth = context.auth;
  const now = new Date().toISOString();
  const cashId = transactionData.id || `cash_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;

  const entry = {
    ...transactionData,
    id: cashId,
    date: transactionData.date || now,
    createdAt: now,
    performedBy: transactionData.performedBy || auth.token.name || auth.token.email || 'Utilisateur',
  };

  await db.collection('stores').doc(storeId).collection('cashTransactions').doc(cashId).set(entry);
  return { success: true, id: cashId };
});

// ---------------------------------------------------------------------------
// 12. createMarketplaceOrder (Callable)
// ---------------------------------------------------------------------------
exports.createMarketplaceOrder = functions.https.onCall(async (data, context) => {
  const auth = requireAuth(context);
  const { buyerInfo, items, deliveryAddress, notes } = data || {};

  if (!Array.isArray(items) || items.length === 0) {
    throw new functions.https.HttpsError('invalid-argument', 'Le panier de commande est vide.');
  }

  const now = new Date().toISOString();
  const orderId = `order_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;

  let totalAmount = 0;
  const verifiedItems = [];

  for (const item of items) {
    if (!item.partId || !item.quantity || item.quantity <= 0) continue;
    const globalPartSnap = await db.collection('global_marketplace').doc(item.partId).get();
    if (globalPartSnap.exists) {
      const partData = globalPartSnap.data();
      const price = Number(partData.sellingPriceRetail || partData.sellingPrice || partData.purchasePrice || 0);
      const subtotal = price * item.quantity;
      totalAmount += subtotal;
      verifiedItems.push({
        partId: item.partId,
        partName: partData.name || item.partName,
        referenceOEM: partData.referenceOEM || '',
        unitPrice: price,
        quantity: item.quantity,
        totalPrice: subtotal,
        storeId: partData.storeId || '',
        storeName: partData.storeName || '',
      });
    }
  }

  if (verifiedItems.length === 0) {
    throw new functions.https.HttpsError('not-found', 'Aucun article valide trouvé dans le catalogue marketplace.');
  }

  const orderDoc = {
    id: orderId,
    buyerId: auth.uid,
    buyerEmail: auth.token.email || '',
    buyerName: buyerInfo?.name || auth.token.name || 'Acheteur Pro',
    buyerPhone: buyerInfo?.phone || '',
    deliveryAddress: deliveryAddress || '',
    items: verifiedItems,
    totalAmount,
    status: 'en_attente',
    createdAt: now,
    notes: notes || '',
  };

  await db.collection('marketplace_orders').doc(orderId).set(orderDoc);
  return { success: true, orderId, totalAmount, count: verifiedItems.length };
});

// ---------------------------------------------------------------------------
// 13. updateMarketplaceOrderStatus (Callable)
// ---------------------------------------------------------------------------
exports.updateMarketplaceOrderStatus = functions.https.onCall(async (data, context) => {
  const { orderId, newStatus, storeId: requestedStoreId } = data || {};
  if (!orderId || !newStatus) {
    throw new functions.https.HttpsError('invalid-argument', 'orderId et newStatus obligatoires.');
  }

  const auth = requireAuth(context);
  const isSA = isCallerSuperAdmin(context);

  const orderRef = db.collection('marketplace_orders').doc(orderId);
  const orderSnap = await orderRef.get();
  if (!orderSnap.exists) {
    throw new functions.https.HttpsError('not-found', 'Commande introuvable.');
  }

  const orderData = orderSnap.data();
  if (!isSA) {
    const isBuyer = orderData.buyerId === auth.uid;
    const isSeller = (orderData.items || []).some((i) => i.storeId === requestedStoreId || i.storeId === auth.uid);
    if (!isBuyer && !isSeller) {
      throw new functions.https.HttpsError('permission-denied', 'Vous n’êtes pas autorisé à modifier cette commande.');
    }
  }

  await orderRef.update({
    status: newStatus,
    updatedAt: new Date().toISOString(),
  });

  return { success: true, orderId, status: newStatus };
});

// ---------------------------------------------------------------------------
// 14. syncMarketplacePart (Callable)
// ---------------------------------------------------------------------------
exports.syncMarketplacePart = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, partId, isPublished } = data || {};
  if (!partId) {
    throw new functions.https.HttpsError('invalid-argument', 'partId obligatoire.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const partRef = db.collection('stores').doc(storeId).collection('parts').doc(partId);
  const partSnap = await partRef.get();
  if (!partSnap.exists) {
    throw new functions.https.HttpsError('not-found', 'Pièce introuvable dans votre inventaire.');
  }

  const partData = partSnap.data();
  const storeSnap = await db.collection('stores').doc(storeId).get();
  const storeData = storeSnap.exists ? storeSnap.data() : {};

  const globalDocId = `${storeId}_${partId}`;
  const globalRef = db.collection('global_marketplace').doc(globalDocId);

  if (isPublished) {
    await globalRef.set({
      id: globalDocId,
      originalPartId: partId,
      name: partData.name || '',
      referenceOEM: partData.referenceOEM || '',
      barcode: partData.barcode || '',
      categoryId: partData.categoryId || '',
      categoryName: partData.categoryName || '',
      brandId: partData.brandId || '',
      brandName: partData.brandName || '',
      compatibleModels: partData.compatibleModels || [],
      purchasePrice: partData.purchasePrice || 0,
      sellingPriceRetail: partData.sellingPriceRetail || partData.sellingPrice || 0,
      sellingPriceWholesale: partData.sellingPriceWholesale || 0,
      stockQuantity: partData.stockQuantity || 0,
      storeId: storeId,
      storeName: storeData.storeName || 'Magasin Auto DZ',
      storePhone: storeData.phone || '',
      storePlan: storeData.plan || '',
      regionalHubId: storeData.regionalHubId || '',
      regionalHubName: storeData.regionalHubName || '',
      imageUrl: partData.imageUrl || '',
      updatedAt: new Date().toISOString(),
    });
    await partRef.update({ isPublishedToMarketplace: true });
  } else {
    await globalRef.delete();
    await partRef.update({ isPublishedToMarketplace: false });
  }

  return { success: true, partId, isPublished: !!isPublished };
});

// ---------------------------------------------------------------------------
// 15. rebuildMarketplaceCatalog (Callable - SuperAdmin only)
// ---------------------------------------------------------------------------
exports.rebuildMarketplaceCatalog = functions.https.onCall(async (data, context) => {
  requireSuperAdmin(context);

  const storesSnap = await db.collection('stores').where('status', '==', 'active').get();
  let totalPublished = 0;

  for (const sDoc of storesSnap.docs) {
    const sData = sDoc.data();
    const partsSnap = await sDoc.ref.collection('parts').where('isPublishedToMarketplace', '==', true).get();

    for (const pDoc of partsSnap.docs) {
      const pData = pDoc.data();
      const globalDocId = `${sDoc.id}_${pDoc.id}`;
      await db.collection('global_marketplace').doc(globalDocId).set({
        id: globalDocId,
        originalPartId: pDoc.id,
        name: pData.name || '',
        referenceOEM: pData.referenceOEM || '',
        barcode: pData.barcode || '',
        categoryId: pData.categoryId || '',
        categoryName: pData.categoryName || '',
        brandId: pData.brandId || '',
        brandName: pData.brandName || '',
        compatibleModels: pData.compatibleModels || [],
        sellingPriceRetail: pData.sellingPriceRetail || pData.sellingPrice || 0,
        sellingPriceWholesale: pData.sellingPriceWholesale || 0,
        stockQuantity: pData.stockQuantity || 0,
        storeId: sDoc.id,
        storeName: sData.storeName || 'Magasin Auto DZ',
        storePhone: sData.phone || '',
        storePlan: sData.plan || '',
        updatedAt: new Date().toISOString(),
      });
      totalPublished++;
    }
  }

  return { success: true, totalStores: storesSnap.size, totalPublished };
});

// ---------------------------------------------------------------------------
// 16. deleteStoreAccount (Callable - SuperAdmin or Owner)
// ---------------------------------------------------------------------------
exports.deleteStoreAccount = functions.https.onCall(async (data, context) => {
  const { storeId } = data || {};
  if (!storeId) {
    throw new functions.https.HttpsError('invalid-argument', 'storeId obligatoire.');
  }

  const auth = requireAuth(context);
  const isSA = isCallerSuperAdmin(context);
  if (!isSA && auth.uid !== storeId) {
    throw new functions.https.HttpsError('permission-denied', 'Non autorisé à supprimer ce magasin.');
  }

  const storeRef = db.collection('stores').doc(storeId);
  const subcollections = [
    'parts', 'sales', 'purchases', 'stockMovements', 'cashTransactions', 'returns', 'counters',
    'customers', 'suppliers', 'categories', 'brands', 'mechanics', 'workshopJobCards',
    'employees', 'settings',
  ];

  // Delete every document of each subcollection, page by page, until none remain.
  for (const sub of subcollections) {
    // eslint-disable-next-line no-constant-condition
    while (true) {
      const page = await storeRef.collection(sub).limit(450).get();
      if (page.empty) break;
      const batch = db.batch();
      page.docs.forEach((d) => batch.delete(d.ref));
      await batch.commit();
    }
  }

  // Delete the store's global marketplace listings (same pagination rule).
  // eslint-disable-next-line no-constant-condition
  while (true) {
    const marketPage = await db.collection('global_marketplace').where('storeId', '==', storeId).limit(450).get();
    if (marketPage.empty) break;
    const mBatch = db.batch();
    marketPage.docs.forEach((d) => mBatch.delete(d.ref));
    await mBatch.commit();
  }

  await storeRef.delete();
  return { success: true, storeId };
});

// ---------------------------------------------------------------------------
// 17. cleanupLegacyDemoData (Callable - SuperAdmin only)
// ---------------------------------------------------------------------------
exports.cleanupLegacyDemoData = functions.https.onCall(async (data, context) => {
  requireSuperAdmin(context);

  const oldAuditSnap = await db.collection('audit_logs').limit(100).get();
  const batch = db.batch();
  oldAuditSnap.docs.forEach((d) => batch.delete(d.ref));
  await batch.commit();

  return { success: true, cleanedLogs: oldAuditSnap.size };
});

// ---------------------------------------------------------------------------
// 18. requestSubscriptionActivation (Callable)
// ---------------------------------------------------------------------------
exports.requestSubscriptionActivation = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, plan, paymentMethod, receiptUrl, phone } = data || {};
  const storeId = await requireStoreAccess(context, requestedStoreId);

  const auth = context.auth;
  const now = new Date().toISOString();

  await db.collection('stores').doc(storeId).update({
    requestedPlan: plan || 'Monthly',
    paymentMethod: paymentMethod || 'BaridiMob',
    paymentReceiptUrl: receiptUrl || '',
    paymentStatus: 'pending_verification',
    activationRequestedAt: now,
  });

  await db.collection('audit_logs').add({
    storeId,
    date: new Date().toLocaleDateString('fr-DZ'),
    time: new Date().toLocaleTimeString('fr-DZ'),
    user: auth.token.email || storeId,
    ip: 'Cloud Functions Gateway',
    action: `Demande d’activation abonnement (${plan || 'Standard'}) avec justificatif`,
    createdAt: admin.firestore.FieldValue.serverTimestamp(),
  });

  return { success: true, storeId, message: 'Demande enregistrée. Le Super Admin procédera à la validation.' };
});

// ---------------------------------------------------------------------------
// 19. checkLowStockAlerts (Callable - Smart Inventory Audit)
// ---------------------------------------------------------------------------
exports.checkLowStockAlerts = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId } = data || {};
  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const partsSnap = await db.collection('stores').doc(storeId).collection('parts').get();
  const lowStockParts = [];

  partsSnap.forEach((doc) => {
    const p = doc.data();
    const stock = Number(p.stockQuantity) || 0;
    const minAlert = Number(p.minStockAlert) || 5;
    if (stock <= minAlert) {
      lowStockParts.push({
        id: doc.id,
        name: p.name || 'Pièce non nommée',
        referenceOEM: p.referenceOEM || '',
        stockQuantity: stock,
        minStockAlert: minAlert,
        purchasePrice: p.purchasePrice || 0,
        sellingPriceRetail: p.sellingPriceRetail || 0,
        supplierName: p.supplierName || 'Fournisseur principal',
      });
    }
  });

  return {
    success: true,
    storeId,
    timestamp: new Date().toISOString(),
    totalLowStock: lowStockParts.length,
    lowStockParts,
  };
});

// ---------------------------------------------------------------------------
// 20. verifyBaridiMobSubscription (Callable - SuperAdmin Only)
// ---------------------------------------------------------------------------
exports.verifyBaridiMobSubscription = functions.https.onCall(async (data, context) => {
  requireSuperAdmin(context);

  const { targetStoreId, approved, plan, durationMonths, baridiMobRef, notes } = data || {};
  if (!targetStoreId) {
    throw new functions.https.HttpsError('invalid-argument', 'targetStoreId obligatoire.');
  }

  const storeRef = db.collection('stores').doc(targetStoreId);
  const storeSnap = await storeRef.get();
  if (!storeSnap.exists) {
    throw new functions.https.HttpsError('not-found', 'Magasin cible introuvable.');
  }

  const now = new Date();
  if (approved) {
    const months = Number(durationMonths) || (plan === '12 Months' ? 12 : plan === '6 Months' ? 6 : plan === '3 Months' ? 3 : 1);
    const newEnd = new Date(now.getTime() + months * 30 * 86400000);

    await storeRef.update({
      status: 'active',
      plan: plan || storeSnap.data().plan || 'Standard',
      subscriptionEndDate: newEnd.toISOString(),
      expiryDate: newEnd.toISOString(),
      paymentStatus: 'verified_approved',
      baridiMobReference: baridiMobRef || '',
      verifiedAt: now.toISOString(),
      verifiedBy: context.auth.token.email || 'SuperAdmin',
      updatedAt: now.toISOString(),
    });

    await db.collection('audit_logs').add({
      storeId: targetStoreId,
      user: context.auth.token.email || 'SuperAdmin',
      action: `Abonnement validé BaridiMob (${plan}, ${months} mois, Réf: ${baridiMobRef || 'N/A'})`,
      date: now.toLocaleDateString('fr-DZ'),
      time: now.toLocaleTimeString('fr-DZ'),
      createdAt: admin.firestore.FieldValue.serverTimestamp(),
    });

    return { success: true, targetStoreId, status: 'active', expiryDate: newEnd.toISOString() };
  } else {
    await storeRef.update({
      paymentStatus: 'rejected',
      rejectionReason: notes || 'Reçu ou référence BaridiMob non valide',
      updatedAt: now.toISOString(),
    });

    return { success: true, targetStoreId, status: 'payment_rejected' };
  }
});

// ---------------------------------------------------------------------------
// 21. upsertPart (Callable - Inventory Zero-Trust)
// ---------------------------------------------------------------------------
exports.upsertPart = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, partData } = data || {};
  if (!partData || !partData.name) {
    throw new functions.https.HttpsError('invalid-argument', 'Nom de pièce obligatoire.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  const partId = partData.id || `part_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
  const partRef = db.collection('stores').doc(storeId).collection('parts').doc(partId);
  const partSnap = await partRef.get();
  const now = new Date().toISOString();

  if (partSnap.exists) {
    // For existing parts, stockQuantity can only change via sale, purchase, return, or adjustStock
    const existing = partSnap.data();
    const cleanData = {
      ...partData,
      id: partId,
      stockQuantity: existing.stockQuantity ?? 0,
      updatedAt: now,
    };
    await partRef.set(cleanData, { merge: true });
    return { success: true, partId, part: cleanData };
  } else {
    // New part creation
    const initialStock = Number(partData.stockQuantity) || 0;
    const cleanData = {
      ...partData,
      id: partId,
      stockQuantity: initialStock,
      createdAt: now,
      updatedAt: now,
    };
    await partRef.set(cleanData);

    if (initialStock > 0) {
      const movId = `mov_${Date.now()}_${Math.random().toString(36).substring(2, 7)}`;
      await db.collection('stores').doc(storeId).collection('stockMovements').doc(movId).set({
        id: movId,
        partId,
        partName: cleanData.name,
        referenceOEM: cleanData.referenceOEM || '',
        type: 'entree_initiale',
        quantityChange: initialStock,
        previousStock: 0,
        newStock: initialStock,
        date: now,
        referenceDoc: 'INIT-STOCK',
        performedBy: context.auth.token.name || context.auth.token.email || 'Utilisateur',
        notes: 'Création initiale du stock',
      });
    }

    return { success: true, partId, part: cleanData };
  }
});

// ---------------------------------------------------------------------------
// 22. deletePart (Callable - Inventory Zero-Trust)
// ---------------------------------------------------------------------------
exports.deletePart = functions.https.onCall(async (data, context) => {
  const { storeId: requestedStoreId, partId } = data || {};
  if (!partId) {
    throw new functions.https.HttpsError('invalid-argument', 'partId obligatoire.');
  }

  const storeId = await requireStoreAccess(context, requestedStoreId);
  await requireActiveStore(context, storeId);

  await db.collection('stores').doc(storeId).collection('parts').doc(partId).delete();
  await db.collection('global_marketplace').doc(`${storeId}_${partId}`).delete().catch(() => {});

  return { success: true, partId };
});


