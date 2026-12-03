# Sample BRD — Field Sales Order App

> Fictional test brief used to verify the RN Project Architect skill. It is intentionally small and has no Figma or backend API specification.

## Product purpose

A mobile application for field sales representatives to visit retail stores, browse an assigned product catalogue, and record draft orders. A salesperson can review their own previous orders. This sample only tests project scaffolding; backend integration is not required.

## User roles

- Salesperson: signs in, views assigned stores and products, creates draft orders, and views their own order history.

## Functional requirements

### Authentication
- AUTH-01: The salesperson can access a login screen.
- AUTH-02: After successful authentication, the salesperson enters the authenticated app. Authentication behaviour is structural only; no backend API is supplied.

### Stores
- STORE-01: The salesperson can view their assigned store list.
- STORE-02: The salesperson can open a store details screen from the list.

### Products
- PROD-01: The salesperson can browse the product catalogue.
- PROD-02: The salesperson can open a product details screen.

### Orders
- ORDER-01: The salesperson can start creating an order for a selected store.
- ORDER-02: The salesperson can review a draft order before submission.
- ORDER-03: The salesperson can view their order history.
- ORDER-04: The salesperson can open an order details screen from history.

### Profile
- PROF-01: The salesperson can view their profile.
- PROF-02: The salesperson can access a settings screen.

## Non-functional requirements
- The app should support iOS and Android.
- The project should use TypeScript.
- The architecture should be maintainable and feature-oriented.
- No brand assets or visual design are provided.
- No backend API documentation is provided. Do not create or integrate API endpoints.

## Navigation notes
- Login is the entry point for unauthenticated users.
- After authentication, the salesperson can access Home, Stores, Products, Orders, and Profile.
- The exact tab/drawer presentation is not specified. The agent should not invent a visual navigation design; it may choose a minimal route structure and document the inferred navigation grouping.
