import React, { useState } from 'react';
import { motion, AnimatePresence } from 'motion/react';
import { 
  Search, SlidersHorizontal, MapPin, Bell, Heart, Star, Sparkles, 
  Compass, Calendar, User, Plane, Building2, Train, Briefcase, 
  ChevronRight, ArrowUpRight, Check, X
} from 'lucide-react';
import { Destination, TravelCategory } from '../types';

const INITIAL_DESTINATIONS: Destination[] = [
  {
    id: 'dest_1',
    title: 'Santorini Caldera',
    location: 'Greece',
    rating: 4.9,
    reviewsCount: 328,
    price: '$1,250',
    period: '5 Days',
    imageUrl: 'https://images.unsplash.com/photo-1570077188670-e3a8d69ac5ff?auto=format&fit=crop&w=800&q=80',
    category: 'packages',
    isFavorite: true,
    tags: ['Coastal', 'Luxury', 'Romantic']
  },
  {
    id: 'dest_2',
    title: 'Kyoto Arashiyama',
    location: 'Japan',
    rating: 4.95,
    reviewsCount: 412,
    price: '$1,420',
    period: '7 Days',
    imageUrl: 'https://images.unsplash.com/photo-1493976040374-85c8e12f0c0e?auto=format&fit=crop&w=800&q=80',
    category: 'packages',
    isFavorite: false,
    tags: ['Culture', 'Temples', 'Nature']
  },
  {
    id: 'dest_3',
    title: 'Amalfi Cliffside',
    location: 'Italy',
    rating: 4.88,
    reviewsCount: 295,
    price: '$1,680',
    period: '6 Days',
    imageUrl: 'https://images.unsplash.com/photo-1533105079780-92b9be482077?auto=format&fit=crop&w=800&q=80',
    category: 'hotels',
    isFavorite: true,
    tags: ['Beach', 'Scenic', 'Dining']
  },
  {
    id: 'dest_4',
    title: 'Swiss Alps Chalet',
    location: 'Switzerland',
    rating: 4.92,
    reviewsCount: 184,
    price: '$1,950',
    period: '4 Days',
    imageUrl: 'https://images.unsplash.com/photo-1530122037265-a5f1f91d3b99?auto=format&fit=crop&w=800&q=80',
    category: 'hotels',
    isFavorite: false,
    tags: ['Mountains', 'Skiing', 'Luxury']
  }
];

const CATEGORIES: TravelCategory[] = [
  { id: 'all', title: 'All', icon: 'Sparkles' },
  { id: 'flights', title: 'Flights', icon: 'Plane' },
  { id: 'hotels', title: 'Hotels', icon: 'Building2' },
  { id: 'trains', title: 'Trains', icon: 'Train' },
  { id: 'packages', title: 'Packages', icon: 'Briefcase' }
];

const AI_PROMPTS = [
  '3 days in Tokyo under $1,000',
  'Romantic weekend in Amalfi Coast',
  'Family eco-tour in Costa Rica',
  'Budget ski trip in Swiss Alps'
];

interface HomeScreenProps {
  onNavigateToScreen?: (screen: string) => void;
}

export const HomeScreen: React.FC<HomeScreenProps> = ({ onNavigateToScreen }) => {
  const [activeCategory, setActiveCategory] = useState<string>('all');
  const [activeTab, setActiveTab] = useState<number>(0);
  const [destinations, setDestinations] = useState<Destination[]>(INITIAL_DESTINATIONS);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [aiPromptInput, setAiPromptInput] = useState<string>('');
  const [showAiModal, setShowAiModal] = useState<boolean>(false);
  const [copiedCode, setCopiedCode] = useState<boolean>(false);
  const [notificationsCount, setNotificationsCount] = useState<number>(2);

  const toggleFavorite = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    setDestinations(prev =>
      prev.map(dest => (dest.id === id ? { ...dest, isFavorite: !dest.isFavorite } : dest))
    );
  };

  const filteredDestinations = destinations.filter(dest => {
    const matchesCategory = activeCategory === 'all' || dest.category === activeCategory;
    const matchesSearch = dest.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          dest.location.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  const handleCopyCode = () => {
    setCopiedCode(true);
    setTimeout(() => setCopiedCode(false), 2000);
  };

  return (
    <div className="flex flex-col h-full overflow-y-auto no-scrollbar pb-24 bg-[#F3F6F9] text-[#0F172A] relative select-none">
      
      {/* 1. Header & Greeting Bar */}
      <motion.div 
        initial={{ opacity: 0, y: -20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, ease: [0.16, 1, 0.3, 1] }}
        className="pt-10 px-5 pb-3 flex items-center justify-between"
      >
        <div className="flex items-center space-x-3">
          {/* Avatar with Status Dot */}
          <div className="relative">
            <img 
              src="https://images.unsplash.com/photo-1534528741775-53994a69daeb?auto=format&fit=crop&w=200&q=80" 
              alt="Alex Rivers" 
              className="w-11 h-11 rounded-full object-cover ring-2 ring-white shadow-sm"
            />
            <span className="absolute bottom-0 right-0 w-3 h-3 bg-[#0D9488] border-2 border-white rounded-full"></span>
          </div>

          <div>
            <div className="flex items-center text-xs font-semibold text-[#64748B] space-x-1">
              <MapPin className="w-3.5 h-3.5 text-[#2563EB]" />
              <span>Paris, France</span>
            </div>
            <h2 className="text-lg font-bold tracking-tight text-[#0F172A]">Good Morning, Alex 👋</h2>
          </div>
        </div>

        {/* Notification Icon */}
        <motion.button 
          whileTap={{ scale: 0.9 }}
          onClick={() => setNotificationsCount(0)}
          className="relative p-2.5 rounded-full bg-white shadow-sm border border-[#E7EDF3] text-[#0F172A] hover:bg-gray-50 transition-colors"
        >
          <Bell className="w-5 h-5" />
          {notificationsCount > 0 && (
            <span className="absolute top-1 right-1 w-2.5 h-2.5 bg-[#2563EB] rounded-full ring-2 ring-white animate-pulse" />
          )}
        </motion.button>
      </motion.div>

      {/* 2. Genie AI Assistant Glassmorphic Banner */}
      <motion.div 
        initial={{ opacity: 0, scale: 0.96, y: 15 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.45, delay: 0.08, ease: [0.16, 1, 0.3, 1] }}
        className="mx-5 my-2 p-4 rounded-2xl glass-card relative overflow-hidden shadow-lg border border-white/70"
        style={{
          background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.88) 0%, rgba(235, 245, 255, 0.75) 100%)'
        }}
      >
        <div className="flex items-center justify-between mb-2">
          <div className="flex items-center space-x-2">
            <div className="p-2 rounded-xl bg-gradient-to-tr from-[#2563EB] to-[#38BDF8] text-white shadow-md">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <span className="text-xs font-bold uppercase tracking-wider text-[#2563EB]">Genie AI Planner</span>
              <h3 className="text-sm font-bold text-[#0F172A]">Where do you want to go next?</h3>
            </div>
          </div>
          <span className="text-[10px] font-semibold bg-[#2563EB]/10 text-[#2563EB] px-2 py-0.5 rounded-full">
            AI Powered
          </span>
        </div>

        {/* AI Input Trigger */}
        <div className="mt-2.5 relative">
          <input 
            type="text"
            value={aiPromptInput}
            onChange={(e) => setAiPromptInput(e.target.value)}
            placeholder="Ask Genie: '3 days in Tokyo under $1,000'..."
            className="w-full pl-9 pr-24 py-2.5 text-xs rounded-xl bg-white/90 border border-[#E7EDF3] text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/40 shadow-inner"
          />
          <Sparkles className="w-4 h-4 text-[#8B5CF6] absolute left-3 top-3" />
          
          <motion.button 
            whileTap={{ scale: 0.94 }}
            onClick={() => setShowAiModal(true)}
            className="absolute right-1.5 top-1.5 px-3 py-1.5 bg-gradient-to-r from-[#2563EB] to-[#8B5CF6] text-white text-xs font-semibold rounded-lg shadow-sm flex items-center space-x-1"
          >
            <span>Generate</span>
            <ArrowUpRight className="w-3 h-3" />
          </motion.button>
        </div>

        {/* Quick Suggestion Chips */}
        <div className="flex space-x-1.5 mt-2.5 overflow-x-auto no-scrollbar pt-1">
          {AI_PROMPTS.map((prompt, idx) => (
            <button
              key={idx}
              onClick={() => setAiPromptInput(prompt)}
              className="text-[10px] whitespace-nowrap px-2.5 py-1 rounded-full bg-white/80 hover:bg-white text-[#475569] border border-[#E7EDF3] font-medium transition-colors"
            >
              ✨ {prompt}
            </button>
          ))}
        </div>
      </motion.div>

      {/* 3. Search Bar & Filter Button */}
      <motion.div 
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.15 }}
        className="mx-5 my-2 flex items-center space-x-2.5"
      >
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-[#94A3B8] absolute left-3.5 top-3.5" />
          <input 
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search flights, hotels, places..."
            className="w-full pl-10 pr-4 py-3 text-xs rounded-2xl bg-white border border-[#E7EDF3] text-[#0F172A] placeholder-[#94A3B8] focus:outline-none focus:ring-2 focus:ring-[#2563EB]/30 shadow-sm"
          />
          {searchQuery && (
            <button 
              onClick={() => setSearchQuery('')}
              className="absolute right-3 top-3 text-gray-400 hover:text-gray-600"
            >
              <X className="w-4 h-4" />
            </button>
          )}
        </div>

        <motion.button 
          whileTap={{ scale: 0.92 }}
          className="p-3 rounded-2xl bg-white border border-[#E7EDF3] text-[#0F172A] shadow-sm hover:bg-gray-50 flex items-center justify-center"
        >
          <SlidersHorizontal className="w-4 h-4 text-[#2563EB]" />
        </motion.button>
      </motion.div>

      {/* 4. Category Pills Bar */}
      <motion.div 
        initial={{ opacity: 0, y: 15 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4, delay: 0.2 }}
        className="px-5 py-2 flex items-center space-x-2 overflow-x-auto no-scrollbar"
      >
        {CATEGORIES.map(cat => {
          const isActive = activeCategory === cat.id;
          return (
            <motion.button
              key={cat.id}
              onClick={() => setActiveCategory(cat.id)}
              whileTap={{ scale: 0.95 }}
              className={`relative px-4 py-2 rounded-2xl text-xs font-semibold whitespace-nowrap transition-all duration-200 flex items-center space-x-1.5 ${
                isActive 
                  ? 'text-white shadow-md shadow-[#2563EB]/25' 
                  : 'bg-white text-[#475569] border border-[#E7EDF3] hover:bg-gray-50'
              }`}
            >
              {isActive && (
                <motion.div
                  layoutId="activeCategoryBg"
                  className="absolute inset-0 rounded-2xl bg-gradient-to-r from-[#2563EB] to-[#38BDF8]"
                  transition={{ type: "spring", stiffness: 380, damping: 30 }}
                />
              )}
              <span className="relative z-10 flex items-center space-x-1">
                {cat.id === 'flights' && <Plane className="w-3.5 h-3.5 inline" />}
                {cat.id === 'hotels' && <Building2 className="w-3.5 h-3.5 inline" />}
                {cat.id === 'trains' && <Train className="w-3.5 h-3.5 inline" />}
                {cat.id === 'packages' && <Briefcase className="w-3.5 h-3.5 inline" />}
                {cat.id === 'all' && <Sparkles className="w-3.5 h-3.5 inline" />}
                <span>{cat.title}</span>
              </span>
            </motion.button>
          );
        })}
      </motion.div>

      {/* 5. Section Header */}
      <div className="px-5 pt-4 pb-2 flex items-center justify-between">
        <div>
          <h3 className="text-base font-bold text-[#0F172A] tracking-tight">Trending Destinations</h3>
          <p className="text-[11px] text-[#64748B]">Curated by TravelGenie AI</p>
        </div>
        <button className="text-xs font-bold text-[#2563EB] flex items-center space-x-0.5 hover:underline">
          <span>See all</span>
          <ChevronRight className="w-3.5 h-3.5" />
        </button>
      </div>

      {/* 6. Destination Cards Horizontal Slider */}
      <div className="px-5 py-2 flex space-x-4 overflow-x-auto no-scrollbar">
        <AnimatePresence>
          {filteredDestinations.map((dest, index) => (
            <motion.div
              key={dest.id}
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, scale: 0.9 }}
              transition={{ duration: 0.4, delay: index * 0.07, ease: [0.16, 1, 0.3, 1] }}
              whileHover={{ y: -4 }}
              className="min-w-[220px] max-w-[220px] bg-white rounded-3xl overflow-hidden shadow-lg border border-[#E7EDF3] flex flex-col justify-between relative group cursor-pointer"
            >
              {/* Image & Overlay */}
              <div className="h-44 relative overflow-hidden">
                <img 
                  src={dest.imageUrl} 
                  alt={dest.title} 
                  className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
                />
                
                {/* Rating Badge */}
                <div className="absolute top-3 left-3 px-2.5 py-1 rounded-full bg-black/40 backdrop-blur-md text-white text-[11px] font-semibold flex items-center space-x-1 border border-white/20">
                  <Star className="w-3 h-3 text-[#F59E0B] fill-[#F59E0B]" />
                  <span>{dest.rating}</span>
                </div>

                {/* Heart Favorite Toggle */}
                <motion.button 
                  whileTap={{ scale: 0.75 }}
                  onClick={(e) => toggleFavorite(dest.id, e)}
                  className="absolute top-3 right-3 p-2 rounded-full bg-white/80 backdrop-blur-md text-[#0F172A] shadow-md hover:bg-white transition-colors"
                >
                  <Heart className={`w-3.5 h-3.5 transition-colors ${dest.isFavorite ? 'text-red-500 fill-red-500' : 'text-gray-600'}`} />
                </motion.button>

                {/* Tags bottom badge */}
                <div className="absolute bottom-2 left-3 flex space-x-1">
                  <span className="text-[9px] font-semibold px-2 py-0.5 rounded-md bg-white/90 text-[#0F172A] backdrop-blur-sm">
                    {dest.period}
                  </span>
                </div>
              </div>

              {/* Card Content */}
              <div className="p-3.5 flex flex-col justify-between flex-1">
                <div>
                  <span className="text-[10px] font-bold tracking-wider text-[#2563EB] uppercase">
                    {dest.location}
                  </span>
                  <h4 className="text-sm font-bold text-[#0F172A] leading-tight mt-0.5 line-clamp-1">
                    {dest.title}
                  </h4>
                </div>

                <div className="mt-3 pt-2.5 border-t border-[#F1F5F9] flex items-center justify-between">
                  <div>
                    <span className="text-[10px] text-[#64748B]">From</span>
                    <div className="text-sm font-extrabold text-[#0F172A]">{dest.price}</div>
                  </div>
                  <motion.button 
                    whileTap={{ scale: 0.9 }}
                    className="p-2 rounded-xl bg-[#F3F6F9] text-[#2563EB] hover:bg-[#2563EB] hover:text-white transition-colors"
                  >
                    <ArrowUpRight className="w-4 h-4" />
                  </motion.button>
                </div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>

        {filteredDestinations.length === 0 && (
          <div className="w-full py-8 text-center text-xs text-[#64748B]">
            No destinations found matching your search.
          </div>
        )}
      </div>

      {/* 7. Special Offer Glass Card */}
      <motion.div 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, delay: 0.3 }}
        className="mx-5 my-4 p-4 rounded-3xl bg-gradient-to-r from-[#0F172A] via-[#1E293B] to-[#0F172A] text-white shadow-xl relative overflow-hidden border border-white/10"
      >
        <div className="absolute right-[-20px] top-[-20px] w-32 h-32 bg-[#2563EB]/30 rounded-full blur-2xl pointer-events-none" />
        <div className="relative z-10 flex items-center justify-between">
          <div className="max-w-[70%]">
            <span className="text-[10px] font-bold text-[#38BDF8] tracking-widest uppercase bg-[#38BDF8]/10 px-2 py-0.5 rounded-full border border-[#38BDF8]/20">
              Limited Offer
            </span>
            <h4 className="text-sm font-bold mt-1.5 text-white">Summer Flight Sale: 20% OFF</h4>
            <p className="text-[11px] text-[#94A3B8] mt-0.5">Use code <span className="font-mono text-white font-bold">GENIE20</span> on international flights.</p>
          </div>

          <motion.button 
            whileTap={{ scale: 0.92 }}
            onClick={handleCopyCode}
            className={`px-3 py-2 text-xs font-semibold rounded-xl flex items-center space-x-1 shadow-md transition-colors ${
              copiedCode ? 'bg-[#0D9488] text-white' : 'bg-[#2563EB] text-white hover:bg-[#1d4ed8]'
            }`}
          >
            {copiedCode ? <Check className="w-3.5 h-3.5" /> : null}
            <span>{copiedCode ? 'Copied!' : 'Claim Code'}</span>
          </motion.button>
        </div>
      </motion.div>

      {/* 8. AI Travel Planner Modal Dialog (Triggered by Generate) */}
      <AnimatePresence>
        {showAiModal && (
          <motion.div 
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 z-50 bg-black/50 backdrop-blur-md flex items-end justify-center"
          >
            <motion.div 
              initial={{ y: "100%" }}
              animate={{ y: 0 }}
              exit={{ y: "100%" }}
              transition={{ type: "spring", damping: 28, stiffness: 300 }}
              className="w-full bg-white rounded-t-3xl p-5 border-t border-gray-200 shadow-2xl"
            >
              <div className="w-12 h-1.5 bg-gray-300 rounded-full mx-auto mb-4" />
              
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center space-x-2">
                  <div className="p-2 bg-[#2563EB]/10 text-[#2563EB] rounded-xl">
                    <Sparkles className="w-5 h-5" />
                  </div>
                  <div>
                    <h3 className="text-base font-bold text-[#0F172A]">AI Trip Generator</h3>
                    <p className="text-xs text-[#64748B]">Generating customized itinerary</p>
                  </div>
                </div>
                <button onClick={() => setShowAiModal(false)} className="p-1.5 text-gray-400 hover:text-gray-600">
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="p-4 rounded-2xl bg-[#F8FAFC] border border-[#E2E8F0] my-3">
                <div className="text-xs font-semibold text-[#0F172A] mb-1">Your Request:</div>
                <div className="text-xs italic text-[#475569]">"{aiPromptInput || '3 days in Tokyo under $1,000'}"</div>
              </div>

              <div className="space-y-2 my-4">
                <div className="flex items-center space-x-2 text-xs text-[#0D9488] font-medium">
                  <Check className="w-4 h-4 text-[#0D9488]" />
                  <span>Matching optimal flights & boutique hotels</span>
                </div>
                <div className="flex items-center space-x-2 text-xs text-[#2563EB] font-medium">
                  <Check className="w-4 h-4 text-[#2563EB]" />
                  <span>Structuring day-by-day sightseeing map</span>
                </div>
                <div className="flex items-center space-x-2 text-xs text-[#8B5CF6] font-medium animate-pulse">
                  <Sparkles className="w-4 h-4 text-[#8B5CF6]" />
                  <span>Optimizing budget & local dining recommendations...</span>
                </div>
              </div>

              <motion.button
                whileTap={{ scale: 0.96 }}
                onClick={() => {
                  setShowAiModal(false);
                  if (onNavigateToScreen) onNavigateToScreen('ai_planner');
                }}
                className="w-full py-3 bg-[#2563EB] text-white text-xs font-bold rounded-2xl shadow-lg shadow-[#2563EB]/30 hover:bg-[#1d4ed8]"
              >
                View Generated Itinerary
              </motion.button>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* 9. Floating iPhone Bottom Navigation Dock */}
      <div className="absolute bottom-3 left-4 right-4 z-40">
        <div className="glass-dock rounded-full px-3 py-2 flex items-center justify-around shadow-2xl">
          {[
            { id: 0, label: 'Home', icon: Sparkles },
            { id: 1, label: 'Discover', icon: Compass },
            { id: 2, label: 'AI Planner', icon: Sparkles, highlight: true },
            { id: 3, label: 'Bookings', icon: Calendar },
            { id: 4, label: 'Profile', icon: User }
          ].map(tab => {
            const Icon = tab.icon;
            const isTabActive = activeTab === tab.id;
            return (
              <motion.button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                whileTap={{ scale: 0.88 }}
                className="relative flex flex-col items-center justify-center p-2 rounded-full"
              >
                {isTabActive && (
                  <motion.div
                    layoutId="activeDockTab"
                    className="absolute inset-0 bg-[#2563EB] rounded-full shadow-md shadow-[#2563EB]/30"
                    transition={{ type: "spring", stiffness: 400, damping: 30 }}
                  />
                )}
                <Icon className={`w-5 h-5 relative z-10 transition-colors ${
                  isTabActive ? 'text-white' : tab.highlight ? 'text-[#8B5CF6]' : 'text-[#64748B]'
                }`} />
                <span className={`text-[9px] font-semibold mt-0.5 relative z-10 transition-colors ${
                  isTabActive ? 'text-white' : 'text-[#64748B]'
                }`}>
                  {tab.label}
                </span>
              </motion.button>
            );
          })}
        </div>
      </div>

    </div>
  );
};
