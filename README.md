# Saasshop122 - Garage Manager DZ

A comprehensive SaaS platform for managing auto parts stores with integrated marketplace functionality.

## Features

- **POS System**: Point of Sale for retail transactions
- **Inventory Management**: Track stock with real-time updates
- **Marketplace Gros**: B2B wholesale marketplace
- **Customer Management**: Track customers and their purchases
- **Supplier Management**: Manage supplier relationships
- **Reports & Analytics**: Comprehensive business insights
- **Multi-language Support**: Arabic & French
- **Regional Hubs**: Support for North African markets

## Tech Stack

- **Frontend**: React 18 + TypeScript + Vite
- **Backend**: Firebase Cloud Functions
- **Database**: Firestore
- **Storage**: Firebase Storage
- **Authentication**: Firebase Auth

## Project Structure

```
src/
├── components/      # React components
├── pages/          # Page components
├── lib/            # Utility functions
├── types.ts        # TypeScript interfaces
└── App.tsx         # Main app component

functions/
├── marketplace.ts  # Marketplace functions
├── orders.ts       # Order management
├── payments.ts     # Payment processing
└── index.ts        # Function exports
```

## Getting Started

```bash
# Install dependencies
npm install

# Development server
npm run dev

# Build
npm run build

# Deploy
npm run deploy:functions
npm run deploy:hosting
```

## License

MIT
