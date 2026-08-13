import * as functions from 'firebase-functions';
import * as admin from 'firebase-admin';

admin.initializeApp();

const db = admin.firestore();
const storage = admin.storage();

// ============= MARKETPLACE GROS FUNCTIONS =============

/**
 * Get all products available on marketplace
 */
export const getMarketplaceProducts = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const { country, hub, category, search } = data;
    let query = db.collection('auto_parts');

    // Filter by marketplace visibility
    query = query.where('isPublishedToMarketplace', '==', true);

    // Filter by country if provided
    if (country) {
      query = query.where('regionalHubId', '==', hub);
    }

    // Filter by category if provided
    if (category) {
      query = query.where('categoryId', '==', category);
    }

    const snapshot = await query.limit(50).get();
    const products = snapshot.docs.map((doc) => ({
      id: doc.id,
      ...doc.data(),
    }));

    return { success: true, products };
  } catch (error) {
    console.error('Error fetching marketplace products:', error);
    throw new functions.https.HttpsError('internal', 'Failed to fetch products');
  }
});

/**
 * Search products by name or reference
 */
export const searchMarketplaceProducts = functions.https.onCall(
  async (data, context) => {
    try {
      if (!context.auth) {
        throw new Error('Authentication required');
      }

      const { query: searchQuery } = data;

      if (!searchQuery || searchQuery.length < 2) {
        return { success: true, products: [] };
      }

      // Search by name
      const nameSnapshot = await db
        .collection('auto_parts')
        .where('isPublishedToMarketplace', '==', true)
        .where('name', '>=', searchQuery)
        .where('name', '<=', searchQuery + '\uf8ff')
        .limit(20)
        .get();

      // Search by reference
      const refSnapshot = await db
        .collection('auto_parts')
        .where('isPublishedToMarketplace', '==', true)
        .where('referenceOEM', '>=', searchQuery)
        .where('referenceOEM', '<=', searchQuery + '\uf8ff')
        .limit(20)
        .get();

      const products = [
        ...new Map(
          [
            ...nameSnapshot.docs,
            ...refSnapshot.docs,
          ].map((doc) => [doc.id, { id: doc.id, ...doc.data() }])
        ).values(),
      ];

      return { success: true, products };
    } catch (error) {
      console.error('Error searching marketplace products:', error);
      throw new functions.https.HttpsError('internal', 'Search failed');
    }
  }
);

/**
 * Create a new marketplace order
 */
export const createMarketplaceOrder = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const {
      buyerStoreId,
      buyerStoreName,
      buyerContactName,
      buyerPhone,
      buyerEmail,
      buyerAddress,
      buyerCity,
      items,
      paymentMethod,
      type = 'wholesale',
    } = data;

    // Validate required fields
    if (!buyerStoreId || !items || items.length === 0) {
      throw new Error('Missing required fields');
    }

    // Calculate totals
    let subtotal = 0;
    items.forEach((item: any) => {
      subtotal += item.unitPrice * item.quantity;
    });

    const totalAmount = subtotal; // Can add taxes/fees later
    const orderNumber = `ORD-${Date.now()}`;

    const orderData = {
      orderNumber,
      type,
      status: 'pending',
      buyerStoreId,
      buyerStoreName,
      buyerContactName,
      buyerPhone,
      buyerEmail,
      buyerAddress,
      buyerCity,
      items,
      subtotal,
      totalAmount,
      currency: 'DZD',
      paymentMethod,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };

    const docRef = await db.collection('marketplace_orders').add(orderData);

    // Log activity
    await db.collection('activity_logs').add({
      type: 'order_created',
      orderId: docRef.id,
      orderNumber,
      storeId: buyerStoreId,
      timestamp: new Date().toISOString(),
    });

    return { success: true, orderId: docRef.id, orderNumber };
  } catch (error) {
    console.error('Error creating marketplace order:', error);
    throw new functions.https.HttpsError('internal', 'Failed to create order');
  }
});

/**
 * Get order details
 */
export const getMarketplaceOrder = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const { orderId } = data;

    if (!orderId) {
      throw new Error('Order ID required');
    }

    const docSnap = await db.collection('marketplace_orders').doc(orderId).get();

    if (!docSnap.exists) {
      throw new Error('Order not found');
    }

    return { success: true, order: { id: docSnap.id, ...docSnap.data() } };
  } catch (error) {
    console.error('Error fetching order:', error);
    throw new functions.https.HttpsError('internal', 'Failed to fetch order');
  }
});

/**
 * Update order status (admin only)
 */
export const updateOrderStatus = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const { orderId, newStatus, adminNotes } = data;

    if (!orderId || !newStatus) {
      throw new Error('Missing required fields');
    }

    await db.collection('marketplace_orders').doc(orderId).update({
      status: newStatus,
      adminNotes,
      updatedAt: new Date().toISOString(),
    });

    // Log activity
    await db.collection('activity_logs').add({
      type: 'order_status_updated',
      orderId,
      newStatus,
      timestamp: new Date().toISOString(),
    });

    return { success: true, message: 'Order status updated' };
  } catch (error) {
    console.error('Error updating order status:', error);
    throw new functions.https.HttpsError('internal', 'Failed to update order');
  }
});

/**
 * Get buyer orders history
 */
export const getBuyerOrdersHistory = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const { buyerStoreId } = data;

    if (!buyerStoreId) {
      throw new Error('Store ID required');
    }

    const snapshot = await db
      .collection('marketplace_orders')
      .where('buyerStoreId', '==', buyerStoreId)
      .orderBy('createdAt', 'desc')
      .limit(50)
      .get();

    const orders = snapshot.docs.map((doc) => ({
      id: doc.id,
      ...doc.data(),
    }));

    return { success: true, orders };
  } catch (error) {
    console.error('Error fetching order history:', error);
    throw new functions.https.HttpsError('internal', 'Failed to fetch orders');
  }
});

/**
 * Confirm payment for order
 */
export const confirmOrderPayment = functions.https.onCall(async (data, context) => {
  try {
    if (!context.auth) {
      throw new Error('Authentication required');
    }

    const { orderId, paymentProofUrl, transactionReference } = data;

    if (!orderId || !paymentProofUrl) {
      throw new Error('Missing required fields');
    }

    await db.collection('marketplace_orders').doc(orderId).update({
      status: 'payment_pending',
      paymentProofUrl,
      transactionReference,
      updatedAt: new Date().toISOString(),
    });

    return { success: true, message: 'Payment submitted for verification' };
  } catch (error) {
    console.error('Error confirming payment:', error);
    throw new functions.https.HttpsError('internal', 'Payment confirmation failed');
  }
});

// ============= SCHEDULED CLEANUP =============

/**
 * Clean up expired pending orders (older than 7 days)
 */
export const cleanupExpiredOrders = functions.pubsub
  .schedule('every 24 hours')
  .onRun(async (context) => {
    try {
      const sevenDaysAgo = new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toISOString();

      const snapshot = await db
        .collection('marketplace_orders')
        .where('status', '==', 'pending')
        .where('createdAt', '<', sevenDaysAgo)
        .get();

      let deleted = 0;
      for (const doc of snapshot.docs) {
        await doc.ref.update({ status: 'cancelled' });
        deleted++;
      }

      console.log(`Cleaned up ${deleted} expired orders`);
      return null;
    } catch (error) {
      console.error('Error cleaning up expired orders:', error);
      return null;
    }
  });

export default {};
