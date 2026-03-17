"use client";

import { useEffect, useMemo, useState } from 'react';
import { AuthPanel } from './components/AuthPanel';
import { WorkspaceActions } from './components/WorkspaceActions';
import type { ReactNode } from 'react';

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

type Summary = {
  organization: { id: number; name: string; slug: string; industry: string };
  user: { name: string; email: string; role: string };
  plans: { id: number; code: string; name: string; monthly_price: number; customer_limit: number; features: string }[];
  customers: { id: number; name: string; email: string; status: string; mrr: number }[];
  subscriptions: { id: number; plan_id: number; status: string; billing_email: string; renewal_date: string }[];
  activities: { id: number; kind: string; title: string; description: string }[];
  audits: { id: number; actor_email: string; action: string; subject: string; details: string }[];
  metrics: { customers: number; subscriptions: number; mrr: number; trialing: number; active: number; past_due: number };
};

async function fetchSummary(token: string): Promise<Summary> {
  const response = await fetch(`${apiBase}/dashboard/summary`, { headers: { authorization: `Bearer ${token}` }, cache: 'no-store' });
  if (!response.ok) throw new Error('Falha ao carregar dashboard');
  return response.json();
}

function money(value: number) {
  return new Intl.NumberFormat('pt-BR', { style: 'currency', currency: 'BRL' }).format(value / 100);
}

function metricLabel(value: number) {
  return new Intl.NumberFormat('pt-BR').format(value);
}

function Badge({ children, tone = 'blue' }: { children: ReactNode; tone?: 'blue' | 'green' | 'amber' | 'rose' }) {
  return <span className={`badge ${tone}`}>{children}</span>;
}

export default function Page() {
  const [token, setToken] = useState<string | null>(null);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const stored = window.localStorage.getItem('tenantflow-token');
    if (stored) {
      setToken(stored);
      void loadSummary(stored);
    }
  }, []);

  async function loadSummary(currentToken: string) {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchSummary(currentToken);
      setSummary(data);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Falha ao carregar workspace');
    } finally {
      setLoading(false);
    }
  }

  async function handleToken(newToken: string) {
    window.localStorage.setItem('tenantflow-token', newToken);
    setToken(newToken);
    await loadSummary(newToken);
  }

  function logout() {
    window.localStorage.removeItem('tenantflow-token');
    setToken(null);
    setSummary(null);
  }

  const revenue = useMemo(() => summary?.metrics.mrr ?? 0, [summary]);

  return (
    <main className="container">
      <section className="hero">
        <div className="pill-row">
          <Badge tone="blue">TenantFlow</Badge>
          <Badge tone="green">Multi-tenant SaaS</Badge>
          <Badge tone="amber">Billing + RBAC + Automations</Badge>
        </div>
        <h1 className="page-title">Uma plataforma SaaS que treina produto, domínio e operação em um único projeto.</h1>
        <p className="lead">
          Workspace multi-tenant com onboarding, planos, assinaturas, clientes, trilha de auditoria e jobs assíncronos. O foco aqui é mostrar um produto bem resolvido: fluxo comercial, experiência clara e backend preparado para escala.
        </p>
      </section>

      <section style={{ marginTop: 20 }}>
        {!token ? <AuthPanel onToken={(newToken) => void handleToken(newToken)} /> : null}
      </section>

      {token && summary ? (
        <>
          <section style={{ marginTop: 20 }} className="metrics">
            <div className="card"><div className="muted">Receita mensal</div><div className="metric-value">{money(revenue)}</div></div>
            <div className="card"><div className="muted">Clientes</div><div className="metric-value">{metricLabel(summary.metrics.customers)}</div></div>
            <div className="card"><div className="muted">Assinaturas</div><div className="metric-value">{metricLabel(summary.metrics.subscriptions)}</div></div>
            <div className="card"><div className="muted">Planos ativos</div><div className="metric-value">{metricLabel(summary.metrics.active)}</div></div>
          </section>

          <section style={{ marginTop: 20 }} className="small-grid">
            <div className="card col-8">
              <p className="section-title">Workspace</p>
              <h2>{summary.organization.name}</h2>
              <p className="muted">Slug: {summary.organization.slug} • Segmento: {summary.organization.industry}</p>
              <div className="pill-row" style={{ marginTop: 12 }}>
                <Badge tone="blue">Usuário: {summary.user.name}</Badge>
                <Badge tone="green">{summary.user.role}</Badge>
                <Badge tone="amber">{summary.user.email}</Badge>
              </div>
            </div>
            <div className="card col-4">
              <p className="section-title">Sessão</p>
              <h2>Autenticação ativa</h2>
              <p className="muted">O token é salvo localmente para navegar entre recargas.</p>
              <button type="button" style={{ marginTop: 12 }} onClick={logout}>Sair</button>
            </div>
          </section>

          <section style={{ marginTop: 20 }}>
            <WorkspaceActions
              token={token}
              plans={summary.plans}
              customers={summary.customers}
              subscriptions={summary.subscriptions}
              onRefresh={async () => {
                if (token) await loadSummary(token);
              }}
            />
          </section>

          <section style={{ marginTop: 20 }} className="small-grid">
            <div className="card col-6">
              <p className="section-title">Planos</p>
              <div className="list">
                {summary.plans.map((plan) => (
                  <div key={plan.code} className="list-item">
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12 }}>
                      <strong>{plan.name}</strong>
                      <span className="badge">{money(plan.monthly_price)}</span>
                    </div>
                    <div className="muted">Limite de clientes: {plan.customer_limit || 'Ilimitado'}</div>
                  </div>
                ))}
              </div>
            </div>
            <div className="card col-6">
              <p className="section-title">Clientes</p>
              <div className="list">
                {summary.customers.map((customer) => (
                  <div key={customer.id} className="list-item">
                    <div style={{ display: 'flex', justifyContent: 'space-between', gap: 12 }}>
                      <strong>{customer.name}</strong>
                      <span className="badge green">{customer.status}</span>
                    </div>
                    <div className="muted">{customer.email} • MRR {money(customer.mrr)}</div>
                  </div>
                ))}
              </div>
            </div>
          </section>

          <section style={{ marginTop: 20 }} className="small-grid">
            <div className="card col-6">
              <p className="section-title">Assinaturas</p>
              <div className="table">
                {summary.subscriptions.map((sub) => (
                  <div key={sub.id} className="table-row">
                    <strong>#{sub.id}</strong>
                    <span className="badge blue">{sub.status}</span>
                    <span className="muted">{sub.billing_email}</span>
                    <span className="muted">Renova em {new Date(sub.renewal_date).toLocaleDateString('pt-BR')}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="card col-6">
              <p className="section-title">Atividade e auditoria</p>
              <div className="timeline">
                {summary.activities.slice(0, 5).map((activity) => (
                  <div key={activity.id} className="list-item">
                    <strong>{activity.title}</strong>
                    <div className="muted">{activity.description}</div>
                  </div>
                ))}
              </div>
              <div style={{ marginTop: 14 }} className="timeline">
                {summary.audits.slice(0, 5).map((audit) => (
                  <div key={audit.id} className="list-item">
                    <strong>{audit.action}</strong>
                    <div className="muted">{audit.subject} • {audit.details}</div>
                  </div>
                ))}
              </div>
            </div>
          </section>
        </>
      ) : null}

      {loading ? <div className="toast">Carregando workspace...</div> : null}
      {error ? <div className="toast err">{error}</div> : null}
    </main>
  );
}
