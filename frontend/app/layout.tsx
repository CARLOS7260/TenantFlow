import './globals.css';
import type { ReactNode } from 'react';

export const metadata = {
  title: 'TenantFlow',
  description: 'Multi-tenant SaaS demo for portfolio and product engineering',
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>{children}</body>
    </html>
  );
}
