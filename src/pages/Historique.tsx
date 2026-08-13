import React, { useState, useEffect } from 'react';
import { MarketplaceOrder } from '../types';

interface HistoriqueProps {
  storeId: string;
  storeName: string;
}

const Historique: React.FC<HistoriqueProps> = ({ storeId, storeName }) => {
  const [orders, setOrders] = useState<MarketplaceOrder[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [selectedOrder, setSelectedOrder] = useState<MarketplaceOrder | null>(null);
  const [filterStatus, setFilterStatus] = useState<string>('all');

  useEffect(() => {
    loadOrders();
  }, []);

  const loadOrders = async () => {
    setIsLoading(true);
    try {
      // Call getBuyerOrdersHistory cloud function
      console.log('Loading orders for store:', storeId);
      // TODO: Integrate with Cloud Functions
    } catch (error) {
      console.error('Error loading orders:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const filteredOrders = filterStatus === 'all' ? orders : orders.filter((o) => o.status === filterStatus);

  const getStatusColor = (status: string): string => {
    const colors: Record<string, string> = {
      pending: '#FFA500',
      payment_pending: '#FF6B6B',
      confirmed: '#4CAF50',
      shipped: '#2196F3',
      delivered: '#8BC34A',
      cancelled: '#999',
    };
    return colors[status] || '#999';
  };

  return (
    <div style={{ padding: '20px' }}>
      <h2>Order History - سجل الطلبات</h2>

      <div style={{ marginBottom: '20px' }}>
        <label htmlFor="status-filter">Filter by Status: </label>
        <select
          id="status-filter"
          value={filterStatus}
          onChange={(e) => setFilterStatus(e.target.value)}
          style={{ padding: '8px', marginLeft: '10px' }}
        >
          <option value="all">All Orders</option>
          <option value="pending">Pending</option>
          <option value="payment_pending">Payment Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="shipped">Shipped</option>
          <option value="delivered">Delivered</option>
          <option value="cancelled">Cancelled</option>
        </select>
      </div>

      {isLoading ? (
        <p>Loading orders...</p>
      ) : filteredOrders.length === 0 ? (
        <p>No orders found</p>
      ) : (
        <div>
          <table
            style={{
              width: '100%',
              borderCollapse: 'collapse',
              marginBottom: '20px',
            }}
          >
            <thead>
              <tr style={{ backgroundColor: '#f0f0f0', borderBottom: '2px solid #333' }}>
                <th style={{ padding: '12px', textAlign: 'left' }}>Order #</th>
                <th style={{ padding: '12px', textAlign: 'left' }}>Date</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Items</th>
                <th style={{ padding: '12px', textAlign: 'right' }}>Total</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Status</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {filteredOrders.map((order) => (
                <tr key={order.id} style={{ borderBottom: '1px solid #ddd' }}>
                  <td style={{ padding: '12px' }}>{order.orderNumber}</td>
                  <td style={{ padding: '12px' }}>{new Date(order.createdAt).toLocaleDateString()}</td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>{order.items.length}</td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>DA {order.totalAmount}</td>
                  <td
                    style={{
                      padding: '12px',
                      textAlign: 'center',
                      color: 'white',
                      backgroundColor: getStatusColor(order.status),
                      borderRadius: '5px',
                    }}
                  >
                    {order.status}
                  </td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>
                    <button onClick={() => setSelectedOrder(order)}>View Details</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>

          {selectedOrder && (
            <div
              style={{
                border: '1px solid #ddd',
                padding: '20px',
                borderRadius: '5px',
                marginTop: '20px',
              }}
            >
              <h3>Order Details - {selectedOrder.orderNumber}</h3>
              <p>
                <strong>Date:</strong> {new Date(selectedOrder.createdAt).toLocaleString()}
              </p>
              <p>
                <strong>Customer:</strong> {selectedOrder.buyerStoreName}
              </p>
              <p>
                <strong>Status:</strong> {selectedOrder.status}
              </p>
              <p>
                <strong>Total:</strong> DA {selectedOrder.totalAmount}
              </p>
              <h4>Items:</h4>
              <ul>
                {selectedOrder.items.map((item, index) => (
                  <li key={index}>
                    {item.partName} (x{item.quantity}) - DA {item.totalPrice}
                  </li>
                ))}
              </ul>
              <button onClick={() => setSelectedOrder(null)}>Close</button>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default Historique;
