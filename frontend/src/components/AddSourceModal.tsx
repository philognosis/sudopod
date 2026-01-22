"use client";

import { useState } from "react";
import Button from "./Button";

interface AddSourceModalProps {
  isOpen: boolean;
  onClose: () => void;
  onSubmit: (data: {
    name: string;
    type: string;
    connection: {
      host: string;
      port: number;
      database: string;
      username: string;
      password: string;
      ssl_enabled: boolean;
    };
  }) => void;
  isSubmitting?: boolean;
}

const DB_TYPES = [
  { value: "postgresql", label: "PostgreSQL" },
  { value: "mysql", label: "MySQL" },
  { value: "sqlite", label: "SQLite" },
];

const DEFAULT_PORTS: Record<string, number> = {
  postgresql: 5432,
  mysql: 3306,
  sqlite: 0,
};

export default function AddSourceModal({ isOpen, onClose, onSubmit, isSubmitting }: AddSourceModalProps) {
  const [name, setName] = useState("");
  const [type, setType] = useState("postgresql");
  const [host, setHost] = useState("localhost");
  const [port, setPort] = useState(5432);
  const [database, setDatabase] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [sslEnabled, setSslEnabled] = useState(false);
  const [error, setError] = useState("");

  if (!isOpen) return null;

  const handleTypeChange = (newType: string) => {
    setType(newType);
    setPort(DEFAULT_PORTS[newType] || 5432);
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setError("");

    if (!name.trim()) {
      setError("Name is required");
      return;
    }
    if (type !== "sqlite" && !host.trim()) {
      setError("Host is required");
      return;
    }
    if (!database.trim()) {
      setError("Database name is required");
      return;
    }

    onSubmit({
      name: name.trim(),
      type,
      connection: {
        host: host.trim(),
        port,
        database: database.trim(),
        username: username.trim(),
        password,
        ssl_enabled: sslEnabled,
      },
    });
  };

  const handleClose = () => {
    setName("");
    setType("postgresql");
    setHost("localhost");
    setPort(5432);
    setDatabase("");
    setUsername("");
    setPassword("");
    setSslEnabled(false);
    setError("");
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/60 backdrop-blur-sm" onClick={handleClose} />

      {/* Modal */}
      <div className="relative glass-card w-full max-w-lg mx-4 p-6 shadow-2xl border border-dark-700">
        <h2 className="text-xl font-bold text-dark-100 mb-6">Add Data Source</h2>

        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Name */}
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">
              Source Name
            </label>
            <input
              type="text"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. Production HR Database"
              className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
            />
          </div>

          {/* Type */}
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">
              Database Type
            </label>
            <div className="flex gap-2">
              {DB_TYPES.map((dbType) => (
                <button
                  key={dbType.value}
                  type="button"
                  onClick={() => handleTypeChange(dbType.value)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
                    type === dbType.value
                      ? "bg-primary-600 text-white"
                      : "bg-dark-800 text-dark-300 hover:bg-dark-700 border border-dark-600"
                  }`}
                >
                  {dbType.label}
                </button>
              ))}
            </div>
          </div>

          {/* Host & Port */}
          {type !== "sqlite" && (
            <div className="grid grid-cols-3 gap-3">
              <div className="col-span-2">
                <label className="block text-sm font-medium text-dark-300 mb-1">Host</label>
                <input
                  type="text"
                  value={host}
                  onChange={(e) => setHost(e.target.value)}
                  placeholder="localhost"
                  className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-dark-300 mb-1">Port</label>
                <input
                  type="number"
                  value={port}
                  onChange={(e) => setPort(parseInt(e.target.value) || 0)}
                  className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
                />
              </div>
            </div>
          )}

          {/* Database */}
          <div>
            <label className="block text-sm font-medium text-dark-300 mb-1">
              {type === "sqlite" ? "Database File Path" : "Database Name"}
            </label>
            <input
              type="text"
              value={database}
              onChange={(e) => setDatabase(e.target.value)}
              placeholder={type === "sqlite" ? "/path/to/database.db" : "my_database"}
              className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
            />
          </div>

          {/* Username & Password */}
          {type !== "sqlite" && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-sm font-medium text-dark-300 mb-1">Username</label>
                <input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="postgres"
                  className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-dark-300 mb-1">Password</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="********"
                  className="w-full px-3 py-2 rounded-lg bg-dark-800 border border-dark-600 text-dark-100 placeholder-dark-500 focus:outline-none focus:border-primary-500 focus:ring-1 focus:ring-primary-500"
                />
              </div>
            </div>
          )}

          {/* SSL */}
          {type !== "sqlite" && (
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                id="ssl"
                checked={sslEnabled}
                onChange={(e) => setSslEnabled(e.target.checked)}
                className="w-4 h-4 rounded border-dark-600 bg-dark-800 text-primary-500 focus:ring-primary-500"
              />
              <label htmlFor="ssl" className="text-sm text-dark-300">
                Enable SSL/TLS
              </label>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="text-sm text-error-400 bg-error-500/10 border border-error-500/20 rounded-lg px-3 py-2">
              {error}
            </div>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-3 pt-4 border-t border-dark-700">
            <Button type="button" variant="ghost" onClick={handleClose} disabled={isSubmitting}>
              Cancel
            </Button>
            <Button type="submit" variant="primary" isLoading={isSubmitting}>
              Add Source
            </Button>
          </div>
        </form>
      </div>
    </div>
  );
}
