import React, { useState } from 'react';
import { HomeScreen } from './components/HomeScreen';
import { Wifi, Battery, Signal, Smartphone, Monitor } from 'lucide-react';

export const App: React.FC = () => {
  const [deviceMode, setDeviceMode] = useState<'iphone' | 'full'>('iphone');
  const [currentScreen, setCurrentScreen] = useState<string>('home');

  return (
    <div className="w-full min-h-screen bg-[#0B1120] flex flex-col items-center justify-center p-4 relative font-sans">
      
      {/* Top Controls & Status Bar Bar Header */}
      <header className="mb-4 text-center z-20 flex flex-col items-center">
        <div className="inline-flex items-center space-x-2 bg-white/10 backdrop-blur-md px-3 py-1 rounded-full border border-white/15 text-white text-xs mb-2">
          <span className="w-2 h-2 rounded-full bg-[#0D9488] animate-pulse"></span>
          <span className="font-bold tracking-wide">TRAVELGENIE MOBILE APP</span>
          <span className="text-gray-400">|</span>
          <span className="text-xs text-gray-300">iPhone Home Screen</span>
        </div>

        {/* View Mode Switcher */}
        <div className="flex items-center bg-slate-800/80 p-1 rounded-xl border border-slate-700/60 shadow-lg">
          <button 
            onClick={() => setDeviceMode('iphone')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-all ${
              deviceMode === 'iphone' 
                ? 'bg-[#2563EB] text-white shadow-md' 
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Smartphone className="w-3.5 h-3.5" />
            <span>iPhone Frame</span>
          </button>

          <button 
            onClick={() => setDeviceMode('full')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-all ${
              deviceMode === 'full' 
                ? 'bg-[#2563EB] text-white shadow-md' 
                : 'text-slate-400 hover:text-white'
            }`}
          >
            <Monitor className="w-3.5 h-3.5" />
            <span>Full Width</span>
          </button>
        </div>
      </header>

      {/* Main Chassis Display Container */}
      <main className="w-full flex justify-center items-center">
        {deviceMode === 'iphone' ? (
          /* iPhone Chassis Container */
          <div className="iphone-frame shadow-2xl">
            
            {/* iOS Status Bar */}
            <div className="pt-3 px-7 flex items-center justify-between text-xs text-[#0F172A] font-semibold select-none z-50 bg-[#F3F6F9]">
              <span>9:41</span>

              {/* Dynamic Island */}
              <div className="dynamic-island">
                <div className="w-2.5 h-2.5 rounded-full bg-slate-900 border border-slate-700"></div>
                <div className="w-2 h-2 rounded-full bg-[#0D9488]"></div>
              </div>

              <div className="flex items-center space-x-1.5">
                <Signal className="w-3.5 h-3.5" />
                <Wifi className="w-3.5 h-3.5" />
                <Battery className="w-4 h-4 text-[#0F172A]" />
              </div>
            </div>

            {/* Screen Content Container */}
            <div className="flex-1 overflow-hidden relative">
              <HomeScreen onNavigateToScreen={(screen) => setCurrentScreen(screen)} />
            </div>

            {/* Home Indicator Bar */}
            <div className="absolute bottom-1 left-1/2 -translate-x-1/2 w-32 h-1 bg-black/40 rounded-full z-50"></div>
          </div>
        ) : (
          /* Full Width Responsive Container */
          <div className="w-full max-w-md h-[840px] bg-[#F3F6F9] rounded-3xl overflow-hidden shadow-2xl relative border border-slate-700">
            <HomeScreen onNavigateToScreen={(screen) => setCurrentScreen(screen)} />
          </div>
        )}
      </main>

      {/* Footer Info */}
      <footer className="mt-4 text-center text-xs text-slate-400">
        <p>TravelGenie Visual Identity & Global Animation System • #F3F6F9, #2563EB, #0F172A</p>
      </footer>
    </div>
  );
};
