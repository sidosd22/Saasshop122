import React, { useState, useEffect } from 'react';
import { MarketplaceOrder } from '../types';

const AdminDashboard: React.FC = () => {
  const [orders, setOrders] = useState<MarketplaceOrder[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [stats, setStats] = useState({
    totalOrders: 0,
    pendingPayment: 0,
    confirmed: 0,
    totalRevenue: 0,
  });

  useEffect(() => {
    loadDashboardData();
  }, []);

  const loadDashboardData = async () => {
    setIsLoading(true);
    try {
      // TODO: Load all orders for admin dashboard
      console.log('Loading admin dashboard data...');

      // Calculate stats from mock data
      setStats({
        totalOrders: 0,
        pendingPayment: 0,
        confirmed: 0,
        totalRevenue: 0,
      });
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const updateOrderStatus = async (orderId: string, newStatus: string) => {
    try {
      // Call updateOrderStatus cloud function
      console.log('Updating order', orderId, 'to', newStatus);
      await loadDashboardData();
    } catch (error) {
      console.error('Error updating order:', error);
    }
  };

  return (
    <div style={{ padding: '20px' }}>
      <h1>Admin Dashboard - لوحة التحكم</h1>

      <div
        style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(250px, 1fr))',
          gap: '20px',
          marginBottom: '30px',
        }}
      >
        <div style={{ backgroundColor: '#e3f2fd', padding: '20px', borderRadius: '5px' }}>
          <h3 style={{ margin: '0 0 10px 0' }}>Total Orders</h3>
          <p style={{ fontSize: '32px', fontWeight: 'bold', margin: '0' }}>{stats.totalOrders}</p>
        </div>

        <div style={{ backgroundColor: '#fff3e0', padding: '20px', borderRadius: '5px' }}>
          <h3 style={{ margin: '0 0 10px 0' }}>Pending Payment</h3>
          <p style={{ fontSize: '32px', fontWeight: 'bold', margin: '0', color: '#F57C00' }}>
            {stats.pendingPayment}
          </p>
        </div>

        <div style={{ backgroundColor: '#e8f5e9', padding: '20px', borderRadius: '5px' }}>
          <h3 style={{ margin: '0 0 10px 0' }}>Confirmed</h3>
          <p style={{ fontSize: '32px', fontWeight: 'bold', margin: '0', color: '#4CAF50' }}>
            {stats.confirmed}
          </p>
        </div>

        <div style={{ backgroundColor: '#f3e5f5', padding: '20px', borderRadius: '5px' }}>
          <h3 style={{ margin: '0 0 10px 0' }}>Total Revenue</h3>
          <p style={{ fontSize: '32px', fontWeight: 'bold', margin: '0', color: '#9C27B0' }}>
            DA {stats.totalRevenue.toLocaleString()}
          </p>
        </div>
      </div>

      <div>
        <h2>All Orders</h2>
        {isLoading ? (
          <p>Loading orders...</p>
        ) : orders.length === 0 ? (
          <p>No orders yet</p>
        ) : (
          <table
            style={{
              width: '100%',
              borderCollapse: 'collapse',
            }}
          >
            <thead>
              <tr style={{ backgroundColor: '#f0f0f0', borderBottom: '2px solid #333' }}>
                <th style={{ padding: '12px', textAlign: 'left' }}>Order #</th>
                <th style={{ padding: '12px', textAlign: 'left' }}>Buyer</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Items</th>
                <th style={{ padding: '12px', textAlign: 'right' }}>Amount</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Status</th>
                <th style={{ padding: '12px', textAlign: 'center' }}>Action</th>
              </tr>
            </thead>
            <tbody>
              {orders.map((order) => (
                <tr key={order.id} style={{ borderBottom: '1px solid #ddd' }}>
                  <td style={{ padding: '12px' }}>{order.orderNumber}</td>
                  <td style={{ padding: '12px' }}>{order.buyerStoreName}</td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>{order.items.length}</td>
                  <td style={{ padding: '12px', textAlign: 'right' }}>DA {order.totalAmount}</td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>{order.status}</td>
                  <td style={{ padding: '12px', textAlign: 'center' }}>
                    <select
                      value={order.status}
                      onChange={(e) => updateOrderStatus(order.id, e.target.value)}
                      style={{ padding: '5px' }}
                    >
                      <option value="pending">Pending</option>
                      <option value="payment_pending">Payment Pending</option>
                      <option value="confirmed">Confirmed</option>
                      <option value="shipped">Shipped</option>
                      <option value="delivered">Delivered</option>
                      <option value="cancelled">Cancelled</option>
                    </select>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
};

export default AdminDashboard;
