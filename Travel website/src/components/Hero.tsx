import React, { useState } from 'react';
import { motion } from 'motion/react';
import { Search, MapPin, Calendar, Users, Plane, Hotel, Sparkles, ArrowRight, Compass } from 'lucide-react';
import { fadeInUp, staggerContainer, scaleSpring, SPRING_TACTILE } from '../utils/motionVariants';

interface HeroProps {
  onSearchSubmit: (query: string, category: string) => void;
  onOpenAiPlanner: () => void;
}

export const Hero: React.FC<HeroProps> = ({ onSearchSubmit, onOpenAiPlanner }) => {
  const [activeSearchTab, setActiveSearchTab] = useState<'all' | 'flights' | 'hotels' | 'ai'>('all');
  const [destination, setDestination] = useState('');
  const [dates, setDates] = useState('');
  const [travelers, setTravelers] = useState('2 Guests');

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (activeSearchTab === 'ai') {
      onOpenAiPlanner();
    } else {
      onSearchSubmit(destination, activeSearchTab);
    }
  };

  return (
    <section className="relative pt-12 pb-20 px-4 sm:px-6 lg:px-8 max-w-7xl mx-auto overflow-hidden">
      
      {/* Background Decorative Ambient Orbs */}
      <div className="absolute top-10 left-1/2 -translate-x-1/2 w-[600px] h-[350px] bg-gradient-to-tr from-sky-300/30 via-cyan-200/20 to-violet-300/30 blur-3xl rounded-full pointer-events-none -z-10" />

      <motion.div
        variants={staggerContainer}
        initial="hidden"
        animate="visible"
        className="text-center max-w-4xl mx-auto space-y-6"
      >

        {/* Feature Pill Badge */}
        <motion.div variants={fadeInUp} className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/80 border border-blue-200/80 shadow-sm backdrop-blur-md text-slate-800 text-xs font-semibold">
          <span className="flex h-2 w-2 rounded-full bg-blue-600 animate-ping" />
          <Sparkles className="w-3.5 h-3.5 text-blue-600" />
          <span>Next-Generation AI Travel Assistant</span>
          <span className="text-slate-400">•</span>
          <span className="text-blue-600 font-bold">TravelGenie 2.0</span>
        </motion.div>

        {/* Hero Title */}
        <motion.h1 
          variants={fadeInUp}
          className="text-4xl sm:text-6xl lg:text-7xl font-extrabold text-slate-900 tracking-tight font-['Outfit'] leading-[1.1]"
        >
          Discover &amp; Plan Your <br className="hidden sm:inline" />
          <span className="bg-gradient-to-r from-blue-600 via-sky-500 to-teal-500 bg-clip-text text-transparent">
            Perfect Journey with AI
          </span>
        </motion.h1>

        {/* Subtitle */}
        <motion.p 
          variants={fadeInUp}
          className="text-lg sm:text-xl text-slate-600 font-normal max-w-2xl mx-auto leading-relaxed font-['Plus_Jakarta_Sans']"
        >
          Personalized day-by-day itineraries, seamless flight &amp; hotel search, and smart local guide insights crafted in seconds.
        </motion.p>

        {/* Hero Travel Search Widget (Glassmorphic Container) */}
        <motion.div 
          variants={fadeInUp}
          className="mt-8 bg-white/80 backdrop-blur-xl border border-white/80 rounded-3xl p-4 sm:p-6 shadow-2xl shadow-slate-900/10 max-w-4xl mx-auto text-left"
        >
          {/* Search Type Selector Tabs */}
          <div className="flex items-center gap-2 mb-4 border-b border-slate-200/60 pb-3 overflow-x-auto">
            {[
              { id: 'all', label: 'All Destinations', icon: Compass },
              { id: 'flights', label: 'Flights', icon: Plane },
              { id: 'hotels', label: 'Hotels', icon: Hotel },
              { id: 'ai', label: 'AI Smart Planner', icon: Sparkles },
            ].map((tab) => {
              const Icon = tab.icon;
              const isActive = activeSearchTab === tab.id;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveSearchTab(tab.id as any)}
                  className={`relative flex items-center gap-2 px-4 py-2 rounded-xl text-xs sm:text-sm font-semibold transition-all whitespace-nowrap ${
                    isActive ? 'text-blue-600 font-bold' : 'text-slate-600 hover:text-slate-900'
                  }`}
                >
                  {isActive && (
                    <motion.div
                      layoutId="searchTabBg"
                      className="absolute inset-0 bg-blue-50 border border-blue-200/60 rounded-xl"
                      transition={SPRING_TACTILE}
                    />
                  )}
                  <span className="relative z-10 flex items-center gap-1.5">
                    <Icon className={`w-4 h-4 ${tab.id === 'ai' ? 'text-violet-500' : ''}`} />
                    {tab.label}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Search Inputs Form */}
          <form onSubmit={handleSubmit} className="grid grid-cols-1 sm:grid-cols-3 lg:grid-cols-7 gap-3 items-center">
            
            {/* Destination Input */}
            <div className="lg:col-span-3 bg-slate-50/80 border border-slate-200/80 rounded-2xl p-3 flex items-center gap-3 focus-within:ring-2 focus-within:ring-blue-500/40 focus-within:bg-white transition-all">
              <MapPin className="w-5 h-5 text-blue-600 shrink-0" />
              <div className="w-full">
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Destination</label>
                <input
                  type="text"
                  placeholder="e.g. Kyoto, Paris, Santorini"
                  value={destination}
                  onChange={(e) => setDestination(e.target.value)}
                  className="w-full bg-transparent text-sm font-semibold text-slate-900 placeholder:text-slate-400 focus:outline-none"
                />
              </div>
            </div>

            {/* Date Picker Input */}
            <div className="lg:col-span-2 bg-slate-50/80 border border-slate-200/80 rounded-2xl p-3 flex items-center gap-3 focus-within:ring-2 focus-within:ring-blue-500/40 focus-within:bg-white transition-all">
              <Calendar className="w-5 h-5 text-sky-500 shrink-0" />
              <div className="w-full">
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Dates</label>
                <input
                  type="text"
                  placeholder="Oct 12 - Oct 19"
                  value={dates}
                  onChange={(e) => setDates(e.target.value)}
                  className="w-full bg-transparent text-sm font-semibold text-slate-900 placeholder:text-slate-400 focus:outline-none"
                />
              </div>
            </div>

            {/* Travelers Selector */}
            <div className="lg:col-span-1 bg-slate-50/80 border border-slate-200/80 rounded-2xl p-3 flex items-center gap-3 focus-within:ring-2 focus-within:ring-blue-500/40 focus-within:bg-white transition-all">
              <Users className="w-5 h-5 text-teal-500 shrink-0" />
              <div className="w-full">
                <label className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Travelers</label>
                <input
                  type="text"
                  value={travelers}
                  onChange={(e) => setTravelers(e.target.value)}
                  className="w-full bg-transparent text-sm font-semibold text-slate-900 focus:outline-none"
                />
              </div>
            </div>

            {/* Search Submit Button (Claymorphic Style) */}
            <div className="lg:col-span-1 w-full">
              <motion.button
                type="submit"
                whileHover={{ scale: 1.03 }}
                whileTap={{ scale: 0.97 }}
                className="w-full h-12 rounded-2xl bg-gradient-to-r from-blue-600 via-sky-600 to-indigo-600 text-white font-bold text-sm flex items-center justify-center gap-2 shadow-lg shadow-blue-500/25 hover:shadow-blue-500/40 transition-all"
              >
                {activeSearchTab === 'ai' ? (
                  <>
                    <Sparkles className="w-4 h-4 text-cyan-300" />
                    <span>Generate</span>
                  </>
                ) : (
                  <>
                    <Search className="w-4 h-4" />
                    <span>Search</span>
                  </>
                )}
              </motion.button>
            </div>

          </form>

        </motion.div>

        {/* Feature Badges Grid */}
        <motion.div variants={fadeInUp} className="pt-4 flex flex-wrap items-center justify-center gap-6 text-slate-500 text-xs font-semibold">
          <span className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-emerald-500" /> Instant Smart Itineraries
          </span>
          <span className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-blue-500" /> Glassmorphic UI &amp; Micro-Animations
          </span>
          <span className="flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-violet-500" /> Reduced-Motion Accessible
          </span>
        </motion.div>

      </motion.div>
    </section>
  );
};
