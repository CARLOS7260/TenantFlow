"use client";

import { useEffect, useMemo, useState } from 'react';

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

type Plan = { id: number; code: string; name: string; monthly_price: number; customer_limit: number };
type Customer = { id: number; name: string; email: string };
type Subscription = { id: number; status: string; billing_email: string; renewal_date: string; plan_id: number };
type Props = {
  token: string;
  plans: Plan[];
  customers: Customer[];
  subscriptions: Subscription[];
  onRefresh: () => Promise<void>;
};

async function request(path: string, token: string, body?: unknown) {
  const response = await fetch(`${apiBase}${path}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json', authorization: `Bearer ${token}` },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) throw new Error(await response.text());
  return response.json();
}

export function WorkspaceActions({ token, plans, customers, subscriptions, onRefresh }: Props) {
  const [customerName, setCustomerName] = useState('Bluebird Labs');
  const [customerEmail, setCustomerEmail] = useState('hello@bluebirdlabs.dev');
  const [customerMrr, setCustomerMrr] = useState(4900);
  const [planCode, setPlanCode] = useState(plans.find((p) => p.code === 'pro')?.code ?? plans[0]?.code ?? 'free');
  const [selectedCustomer, setSelectedCustomer] = useState<number>(customers[0]?.id ?? 0);
  const [selectedSubscription, setSelectedSubscription] = useState<number>(subscriptions[0]?.id ?? 0);
  const [selectedUpgradePlan, setSelectedUpgradePlan] = useState(plans[1]?.code ?? plans[0]?.code ?? 'pro');
  const [feedback, setFeedback] = useState<string | null>(null);

  const sortedPlans = useMemo(() => [...plans].sort((a, b) => a.monthly_price - b.monthly_price), [plans]);

  useEffect(() => {
    if (customers.length && !customers.some((customer) => customer.id === selectedCustomer)) {
      setSelectedCustomer(customers[0].id);
    }
  }, [customers, selectedCustomer]);

  useEffect(() => {
    if (subscriptions.length && !subscriptions.some((subscription) => subscription.id === selectedSubscription)) {
      setSelectedSubscription(subscriptions[0].id);
    }
  }, [subscriptions, selectedSubscription]);

  useEffect(() => {
    if (plans.length && !plans.some((plan) => plan.code === planCode)) {
      setPlanCode(plans[0].code);
    }
    if (plans.length && !plans.some((plan) => plan.code === selectedUpgradePlan)) {
      setSelectedUpgradePlan(plans[0].code);
    }
  }, [plans, planCode, selectedUpgradePlan]);

  async function run(action: () => Promise<unknown>, okMessage: string) {
    setFeedback(null);
    try {
      await action();
      setFeedback(okMessage);
      await onRefresh();
    } catch (error) {
      setFeedback(error instanceof Error ? error.message : 'Falha inesperada');
    }
  }

  return (
    <div className="actions">
      <div className="card">
        <p className="section-title">Ações operacionais</p>
        <h2>Gerenciar clientes e assinaturas</h2>
        <div className="grid-3" style={{ marginTop: 16 }}>
          <div className="form-grid">
            <strong>Novo cliente</strong>
            <input value={customerName} onChange={(e) => setCustomerName(e.target.value)} placeholder="Nome do cliente" />
            <input value={customerEmail} onChange={(e) => setCustomerEmail(e.target.value)} placeholder="Email" />
            <input type="number" value={customerMrr} onChange={(e) => setCustomerMrr(Number(e.target.value))} placeholder="MRR" />
            <button type="button" onClick={() => void run(() => request('/customers', token, { name: customerName, email: customerEmail, mrr: customerMrr }), 'Cliente criado')}>Criar cliente</button>
          </div>

          <div className="form-grid">
            <strong>Nova assinatura</strong>
            <select value={selectedCustomer} onChange={(e) => setSelectedCustomer(Number(e.target.value))}>
              {customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.name}</option>)}
            </select>
            <select value={planCode} onChange={(e) => setPlanCode(e.target.value)}>
              {sortedPlans.map((plan) => <option key={plan.code} value={plan.code}>{plan.name} - R$ {(plan.monthly_price / 100).toFixed(2)}</option>)}
            </select>
            <button type="button" onClick={() => void run(() => request('/subscriptions', token, { customer_id: selectedCustomer, plan_code: planCode, billing_email: customerEmail }), 'Assinatura criada')}>Criar assinatura</button>
          </div>

          <div className="form-grid">
            <strong>Upgrade / Renovação</strong>
            <select value={selectedSubscription} onChange={(e) => setSelectedSubscription(Number(e.target.value))}>
              {subscriptions.map((subscription) => <option key={subscription.id} value={subscription.id}>#{subscription.id} - {subscription.status}</option>)}
            </select>
            <select value={selectedUpgradePlan} onChange={(e) => setSelectedUpgradePlan(e.target.value)}>
              {sortedPlans.map((plan) => <option key={plan.code} value={plan.code}>{plan.name}</option>)}
            </select>
            <button type="button" onClick={() => void run(() => request('/billing/upgrade', token, { subscription_id: selectedSubscription, plan_code: selectedUpgradePlan }), 'Upgrade aplicado')}>Aplicar upgrade</button>
            <button type="button" onClick={() => void run(() => request('/billing/simulate-renewal', token, { subscription_id: selectedSubscription }), 'Renovação enfileirada')}>Simular renovação</button>
            <button type="button" onClick={() => void run(() => request('/billing/simulate-trial-ending', token, { subscription_id: selectedSubscription }), 'Trial marcado como expiring')}>Simular trial ending</button>
          </div>
        </div>
        {feedback ? <div className="toast" style={{ marginTop: 16 }}>{feedback}</div> : null}
      </div>
    </div>
  );
}
