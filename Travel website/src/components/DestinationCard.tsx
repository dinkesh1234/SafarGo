import React from 'react';
import { motion } from 'motion/react';
import { MapPin, Star, ArrowRight, Bookmark } from 'lucide-react';
import { glassCardHover, SPRING_TACTILE } from '../utils/motionVariants';

export interface DestinationItem {
  id: string;
  title: string;
  location: string;
  price: string;
  rating?: number;
  tag?: string;
  imageUrl?: string;
  description?: string;
}

interface DestinationCardProps {
  destination: DestinationItem;
  onSelect: (destination: DestinationItem) => void;
  onSave?: (id: string) => void;
  isSaved?: boolean;
}

export const DestinationCard: React.FC<DestinationCardProps> = ({
  destination,
  onSelect,
  onSave,
  isSaved = false,
}) => {
  return (
    <motion.div
      variants={glassCardHover}
      initial="initial"
      whileHover="hover"
      whileTap="tap"
      className="group relative bg-white/80 backdrop-blur-xl border border-white/80 rounded-3xl overflow-hidden shadow-lg hover:shadow-2xl transition-all duration-300 flex flex-col justify-between"
    >
      {/* Card Header & Image Presentation */}
      <div className="relative h-52 w-full overflow-hidden bg-gradient-to-br from-slate-200 via-sky-100 to-blue-200">
        
        {/* Destination Image or Fallback Decorative Pattern */}
        {destination.imageUrl ? (
          <motion.img
            src={destination.imageUrl}
            alt={destination.title}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500 ease-out"
          />
        ) : (
          <div className="w-full h-full flex items-center justify-center bg-gradient-to-tr from-blue-600/10 via-sky-400/20 to-teal-400/10 p-6 text-center">
            <span className="text-4xl font-extrabold text-blue-600/30 font-['Outfit'] select-none">
              {destination.title.substring(0, 2).toUpperCase()}
            </span>
          </div>
        )}

        {/* Top Badges Overlay */}
        <div className="absolute top-4 left-4 right-4 flex items-center justify-between z-10">
          {destination.tag ? (
            <span className="px-3 py-1 rounded-full text-[11px] font-bold tracking-wide uppercase bg-slate-900/80 text-white backdrop-blur-md shadow-sm">
              {destination.tag}
            </span>
          ) : (
            <span />
          )}

          {onSave && (
            <button
              onClick={(e) => {
                e.stopPropagation();
                onSave(destination.id);
              }}
              className={`p-2.5 rounded-full backdrop-blur-md border transition-all ${
                isSaved
                  ? 'bg-blue-600 text-white border-blue-500 shadow-md'
                  : 'bg-white/80 text-slate-700 border-white/60 hover:bg-white'
              }`}
              aria-label="Save destination"
            >
              <Bookmark className="w-4 h-4" fill={isSaved ? 'currentColor' : 'none'} />
            </button>
          )}
        </div>

        {/* Bottom Image Backdrop Gradient */}
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/60 via-transparent to-transparent pointer-events-none" />

        {/* Title & Rating overlay on Image */}
        <div className="absolute bottom-3 left-4 right-4 text-white z-10">
          {typeof destination.rating === 'number' && (
            <div className="flex items-center gap-1 text-amber-300 text-xs font-bold mb-1">
              <Star className="w-3.5 h-3.5 fill-amber-300" />
              <span>{destination.rating.toFixed(1)}</span>
            </div>
          )}
          <h3 className="text-lg font-extrabold tracking-tight font-['Outfit'] text-white drop-shadow-sm leading-snug">
            {destination.title}
          </h3>
        </div>
      </div>

      {/* Card Body Content */}
      <div className="p-5 space-y-4 flex-1 flex flex-col justify-between">
        
        <div>
          <div className="flex items-center gap-1.5 text-slate-500 text-xs font-semibold mb-2">
            <MapPin className="w-3.5 h-3.5 text-blue-600 shrink-0" />
            <span>{destination.location}</span>
          </div>

          {destination.description && (
            <p className="text-slate-600 text-xs leading-relaxed line-clamp-2">
              {destination.description}
            </p>
          )}
        </div>

        {/* Card Action & Price Footer */}
        <div className="pt-3 border-t border-slate-100 flex items-center justify-between">
          <div>
            <span className="block text-[10px] font-bold text-slate-400 uppercase tracking-wider">Starting from</span>
            <span className="text-lg font-extrabold text-blue-600 font-['Outfit']">
              {destination.price}
            </span>
          </div>

          <motion.button
            whileHover={{ scale: 1.05 }}
            whileTap={{ scale: 0.95 }}
            onClick={() => onSelect(destination)}
            className="flex items-center gap-1.5 px-4 py-2 rounded-full bg-slate-900 hover:bg-blue-600 text-white font-semibold text-xs transition-colors shadow-sm"
          >
            <span>Details</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </motion.button>
        </div>

      </div>
    </motion.div>
  );
};
