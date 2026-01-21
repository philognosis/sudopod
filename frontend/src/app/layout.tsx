import type { Metadata } from "next";
import localFont from "next/font/local";
import "./globals.css";

const geistSans = localFont({
  src: "./fonts/GeistVF.woff",
  variable: "--font-geist-sans",
  weight: "100 900",
});
const geistMono = localFont({
  src: "./fonts/GeistMonoVF.woff",
  variable: "--font-geist-mono",
  weight: "100 900",
});

export const metadata: Metadata = {
  title: "Sudopod - Synthetic Data Generator",
  description: "Synthetix Foundry - Enterprise-grade synthetic data generation with privacy guarantees",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark">
      <body
        className={`${geistSans.variable} ${geistMono.variable} antialiased bg-dark-950 text-dark-50 min-h-screen`}
      >
        <div className="min-h-screen flex flex-col">
          {/* Header */}
          <header className="border-b border-dark-800 bg-dark-900/50 backdrop-blur-sm sticky top-0 z-40">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <div className="flex items-center justify-between h-16">
                {/* Logo */}
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-primary-500 to-accent-500 flex items-center justify-center">
                    <span className="text-white font-bold text-lg">S</span>
                  </div>
                  <div>
                    <h1 className="text-lg font-bold text-dark-100">Sudopod</h1>
                    <p className="text-xs text-dark-500">Synthetix Foundry</p>
                  </div>
                </div>

                {/* Nav */}
                <nav className="flex items-center gap-6">
                  <a href="/" className="text-dark-300 hover:text-dark-100 transition-colors text-sm font-medium">
                    Dashboard
                  </a>
                  <a href="/sources" className="text-dark-500 hover:text-dark-100 transition-colors text-sm font-medium">
                    Data Sources
                  </a>
                  <a href="/jobs" className="text-dark-500 hover:text-dark-100 transition-colors text-sm font-medium">
                    Jobs
                  </a>
                </nav>
              </div>
            </div>
          </header>

          {/* Main content */}
          <main className="flex-grow">
            {children}
          </main>

          {/* Footer */}
          <footer className="border-t border-dark-800 py-4 mt-auto">
            <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
              <p className="text-center text-dark-500 text-sm">
                Sudopod - Secure Synthetic Data Generation
              </p>
            </div>
          </footer>
        </div>
      </body>
    </html>
  );
}
