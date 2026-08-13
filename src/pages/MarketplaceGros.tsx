import React, { useState } from 'react';
import { MarketplaceOrderItem } from '../types';

interface MarketplaceGrosProps {
  storeId: string;
  storeName: string;
}

const MarketplaceGros: React.FC<MarketplaceGrosProps> = ({ storeId, storeName }) => {
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('');
  const [cart, setCart] = useState<MarketplaceOrderItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [products, setProducts] = useState<any[]>([]);

  const handleSearch = async () => {
    setIsLoading(true);
    try {
      // Call searchMarketplaceProducts cloud function
      console.log('Searching for:', searchQuery);
      // TODO: Integrate with Cloud Functions
    } catch (error) {
      console.error('Search error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const addToCart = (product: any) => {
    const existingItem = cart.find((item) => item.partId === product.id);
    if (existingItem) {
      setCart(
        cart.map((item) =>
          item.partId === product.id
            ? { ...item, quantity: item.quantity + 1, totalPrice: (item.quantity + 1) * item.unitPrice }
            : item
        )
      );
    } else {
      setCart([
        ...cart,
        {
          partId: product.id,
          partName: product.name,
          referenceOEM: product.referenceOEM,
          barcode: product.barcode,
          quantity: 1,
          unitPrice: product.sellingPriceWholesale || product.sellingPrice,
          totalPrice: product.sellingPriceWholesale || product.sellingPrice,
          sellerStoreId: product.storeId,
          sellerStoreName: product.storeName,
        },
      ]);
    }
  };

  const removeFromCart = (partId: string) => {
    setCart(cart.filter((item) => item.partId !== partId));
  };

  const submitOrder = async () => {
    if (cart.length === 0) {
      alert('Cart is empty');
      return;
    }

    try {
      setIsLoading(true);
      // Call createMarketplaceOrder cloud function
      console.log('Submitting order with items:', cart);
      // TODO: Integrate with Cloud Functions
      setCart([]); // Clear cart on success
    } catch (error) {
      console.error('Order submission error:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const cartTotal = cart.reduce((sum, item) => sum + item.totalPrice, 0);

  return (
    <div style={{ padding: '20px' }}>
      <h2>Marketplace Gros - سوق الجملة</h2>

      <div style={{ marginBottom: '20px', display: 'flex', gap: '10px' }}>
        <input
          type="text"
          placeholder="Search products..."
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
          style={{ flex: 1, padding: '10px' }}
        />
        <button onClick={handleSearch} disabled={isLoading}>
          {isLoading ? 'Searching...' : 'Search'}
        </button>
      </div>

      <div style={{ display: 'flex', gap: '20px' }}>
        <div style={{ flex: 2 }}>
          <h3>Available Products</h3>
          {products.length === 0 ? (
            <p>No products found. Try searching...</p>
          ) : (
            <div style={{ display: 'grid', gap: '10px' }}>
              {products.map((product) => (
                <div
                  key={product.id}
                  style={{
                    border: '1px solid #ddd',
                    padding: '10px',
                    borderRadius: '5px',
                  }}
                >
                  <h4>{product.name}</h4>
                  <p>Reference: {product.referenceOEM}</p>
                  <p>Store: {product.storeName}</p>
                  <p>Wholesale Price: DA {product.sellingPriceWholesale || product.sellingPrice}</p>
                  <p>Stock: {product.stockQuantity}</p>
                  <button onClick={() => addToCart(product)}>Add to Cart</button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div style={{ flex: 1, border: '1px solid #ddd', padding: '15px', borderRadius: '5px' }}>
          <h3>Shopping Cart</h3>
          {cart.length === 0 ? (
            <p>Cart is empty</p>
          ) : (
            <>
              {cart.map((item) => (
                <div
                  key={item.partId}
                  style={{
                    display: 'flex',
                    justifyContent: 'space-between',
                    marginBottom: '10px',
                    paddingBottom: '10px',
                    borderBottom: '1px solid #eee',
                  }}
                >
                  <div>
                    <p style={{ margin: '0 0 5px 0' }}>{item.partName}</p>
                    <small>{item.quantity} x DA {item.unitPrice}</small>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <p style={{ margin: '0 0 5px 0' }}>DA {item.totalPrice}</p>
                    <button
                      onClick={() => removeFromCart(item.partId)}
                      style={{ fontSize: '12px', padding: '5px 10px' }}
                    >
                      Remove
                    </button>
                  </div>
                </div>
              ))}
              <div style={{ borderTop: '2px solid #333', marginTop: '10px', paddingTop: '10px' }}>
                <p style={{ fontSize: '18px', fontWeight: 'bold', margin: '0' }}>
                  Total: DA {cartTotal}
                </p>
              </div>
              <button
                onClick={submitOrder}
                disabled={isLoading}
                style={{
                  width: '100%',
                  padding: '10px',
                  marginTop: '10px',
                  backgroundColor: '#4CAF50',
                  color: 'white',
                  border: 'none',
                  borderRadius: '5px',
                  cursor: isLoading ? 'not-allowed' : 'pointer',
                }}
              >
                {isLoading ? 'Submitting...' : 'Submit Order'}
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default MarketplaceGros;
