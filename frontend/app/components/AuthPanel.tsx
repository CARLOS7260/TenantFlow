"use client";

import { useState } from 'react';

const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL ?? 'http://localhost:8000';

type Props = { onToken: (token: string) => void };

async function postJson(path: string, body?: unknown) {
  const response = await fetch(`${apiBase}${path}`, {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    throw new Error(await response.text());
  }
  return response.json();
}

export function AuthPanel({ onToken }: Props) {
  const [loginEmail, setLoginEmail] = useState('owner@acme-studio.dev');
  const [loginPassword, setLoginPassword] = useState('demo1234');
  const [orgName, setOrgName] = useState('Northwind Studio');
  const [slug, setSlug] = useState('northwind-studio');
  const [ownerName, setOwnerName] = useState('Seu Nome');
  const [ownerEmail, setOwnerEmail] = useState('you@northwind.studio');
  const [password, setPassword] = useState('demo1234');
  const [message, setMessage] = useState<string | null>(null);

  async function login() {
    setMessage(null);
    try {
      const data = await postJson('/auth/login', { email: loginEmail, password: loginPassword });
      onToken(data.access_token);
      setMessage('Login realizado com sucesso.');
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Falha no login');
    }
  }

  async function onboard() {
    setMessage(null);
    try {
      const data = await postJson('/orgs/onboard', {
        organization_name: orgName,
        slug,
        owner_name: ownerName,
        owner_email: ownerEmail,
        password,
      });
      onToken(data.access_token);
      setMessage('Workspace criado e autenticado.');
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Falha no onboarding');
    }
  }

  async function loadDemo() {
    setMessage(null);
    try {
      const data = await postJson('/demo/seed');
      onToken(data.access_token);
      setMessage('Workspace demo carregado.');
    } catch (error) {
      setMessage(error instanceof Error ? error.message : 'Falha ao carregar demo');
    }
  }

  return (
    <div className="grid-2">
      <div className="card">
        <p className="section-title">Acesso</p>
        <h2>Entrar na workspace</h2>
        <p className="muted">Use a conta demo ou a que você criar pelo onboarding.</p>
        <div className="form-grid" style={{ marginTop: 16 }}>
          <input value={loginEmail} onChange={(e) => setLoginEmail(e.target.value)} placeholder="Email" />
          <input type="password" value={loginPassword} onChange={(e) => setLoginPassword(e.target.value)} placeholder="Senha" />
          <div className="actions-row">
            <button type="button" onClick={() => void login()}>Entrar</button>
            <button type="button" onClick={() => void loadDemo()}>Carregar demo</button>
          </div>
        </div>
      </div>

      <div className="card">
        <p className="section-title">Onboarding</p>
        <h2>Criar workspace</h2>
        <p className="muted">Simula o fluxo inicial de um novo cliente entrando na plataforma.</p>
        <div className="form-grid" style={{ marginTop: 16 }}>
          <div className="inline-2">
            <input value={orgName} onChange={(e) => setOrgName(e.target.value)} placeholder="Nome da organização" />
            <input value={slug} onChange={(e) => setSlug(e.target.value)} placeholder="slug" />
          </div>
          <div className="inline-2">
            <input value={ownerName} onChange={(e) => setOwnerName(e.target.value)} placeholder="Nome do owner" />
            <input value={ownerEmail} onChange={(e) => setOwnerEmail(e.target.value)} placeholder="Email do owner" />
          </div>
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Senha" />
          <button type="button" onClick={() => void onboard()}>Criar workspace</button>
        </div>
      </div>
      {message ? <div className="toast ok" style={{ gridColumn: '1 / -1' }}>{message}</div> : null}
    </div>
  );
}
