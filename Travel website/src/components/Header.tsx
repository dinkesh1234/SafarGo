import React, { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { Compass, Menu, X, Sparkles, User, Globe } from 'lucide-react';
import { glassCardHover, SPRING_TACTILE } from '../utils/motionVariants';

interface HeaderProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  onOpenAuth: () => void;
}

export const Header: React.FC<HeaderProps> = ({ activeTab, setActiveTab, onOpenAuth }) => {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems = [
    { id: 'explore', label: 'Explore' },
    { id: 'search', label: 'Flights & Hotels' },
    { id: 'ai-plan', label: 'AI Itinerary' },
    { id: 'profile', label: 'My Saved Trips' },
  ];

  return (
    <header className="sticky top-0 z-40 w-full backdrop-blur-md bg-white/70 border-b border-white/60 shadow-sm transition-all duration-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-20 flex items-center justify-between">
        
        {/* Brand Logo & Tagline */}
        <motion.div 
          className="flex items-center gap-3 cursor-pointer"
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          onClick={() => setActiveTab('explore')}
        >
          <div className="w-11 h-11 rounded-2xl bg-gradient-to-tr from-blue-600 via-sky-500 to-cyan-400 flex items-center justify-center text-white shadow-lg shadow-blue-500/25">
            <Compass className="w-6 h-6 animate-pulse" />
          </div>
          <div>
            <span className="text-2xl font-extrabold tracking-tight text-slate-900 font-['Outfit'] block leading-none">
              TravelGenie
            </span>
            <span className="text-[11px] font-semibold text-blue-600 tracking-wide uppercase font-['Plus_Jakarta_Sans'] block mt-1">
              Your Journey. Reimagined.
            </span>
          </div>
        </motion.div>

        {/* Desktop Navigation */}
        <nav className="hidden md:flex items-center gap-1 bg-slate-100/80 p-1.5 rounded-full border border-slate-200/60 shadow-inner">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`relative px-5 py-2 rounded-full text-sm font-semibold transition-colors duration-200 ${
                  isActive ? 'text-blue-600 font-bold' : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {isActive && (
                  <motion.div
                    layoutId="activeTabPill"
                    className="absolute inset-0 bg-white rounded-full shadow-sm border border-slate-200/50"
                    transition={SPRING_TACTILE}
                  />
                )}
                <span className="relative z-10 flex items-center gap-1.5">
                  {item.id === 'ai-plan' && <Sparkles className="w-4 h-4 text-violet-500" />}
                  {item.label}
                </span>
              </button>
            );
          })}
        </nav>

        {/* Action Controls */}
        <div className="hidden md:flex items-center gap-3">
          <button 
            onClick={onOpenAuth}
            className="flex items-center gap-2 px-4 py-2 rounded-full text-sm font-semibold text-slate-700 hover:bg-slate-100 border border-slate-200 transition-colors"
          >
            <User className="w-4 h-4" />
            Sign In
          </button>

          <motion.button
            whileHover={{ scale: 1.04 }}
            whileTap={{ scale: 0.96 }}
            onClick={() => setActiveTab('ai-plan')}
            className="flex items-center gap-2 px-5 py-2.5 rounded-full bg-gradient-to-r from-blue-600 to-indigo-600 text-white font-semibold text-sm shadow-md hover:shadow-blue-500/20 transition-all"
          >
            <Sparkles className="w-4 h-4 text-cyan-300" />
            Plan Trip with AI
          </motion.button>
        </div>

        {/* Mobile Hamburger Button */}
        <div className="md:hidden flex items-center">
          <button
            onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
            className="p-2 rounded-xl text-slate-700 hover:bg-slate-100 transition-colors"
            aria-label="Toggle Navigation Menu"
          >
            {mobileMenuOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
          </button>
        </div>
      </div>

      {/* Animated Mobile Navigation Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            className="md:hidden bg-white/95 backdrop-blur-lg border-b border-slate-200 px-4 pt-2 pb-6 space-y-3 shadow-lg"
          >
            {navItems.map((item) => (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`w-full text-left px-4 py-3 rounded-xl text-base font-semibold transition-colors flex items-center justify-between ${
                  activeTab === item.id ? 'bg-blue-50 text-blue-600' : 'text-slate-700 hover:bg-slate-50'
                }`}
              >
                <span>{item.label}</span>
                {item.id === 'ai-plan' && <Sparkles className="w-5 h-5 text-violet-500" />}
              </button>
            ))}
            <div className="pt-2 flex flex-col gap-2">
              <button 
                onClick={() => { onOpenAuth(); setMobileMenuOpen(false); }}
                className="w-full py-3 rounded-xl border border-slate-200 text-slate-700 font-semibold"
              >
                Sign In
              </button>
              <button 
                onClick={() => { setActiveTab('ai-plan'); setMobileMenuOpen(false); }}
                className="w-full py-3 rounded-xl bg-blue-600 text-white font-semibold shadow-sm"
              >
                Plan Trip with AI
              </button>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  );
};
