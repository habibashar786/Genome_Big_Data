import { motion } from 'motion/react';
import { useMotionPreferences } from './motionContext';

const PAIRS = [36, 62, 88, 114, 140, 166, 192, 218, 244, 270, 296, 322];

export default function ScientificScene() {
  const { ambient, staticMode } = useMotionPreferences();
  const transition = staticMode ? { duration: 0 } : { duration: 8, repeat: ambient ? Infinity : 0, ease: 'easeInOut' };

  return (
    <div className="scientific-scene" aria-hidden="true">
      <svg viewBox="0 0 640 440" role="img">
        <defs>
          <radialGradient id="cellGlow"><stop stopColor="#53e6c2" stopOpacity=".28"/><stop offset="1" stopColor="#08131d" stopOpacity="0"/></radialGradient>
          <linearGradient id="strand" x1="0" x2="1"><stop stopColor="#60d9ff"/><stop offset="1" stopColor="#9b8cff"/></linearGradient>
          <filter id="softGlow"><feGaussianBlur stdDeviation="5" result="blur"/><feMerge><feMergeNode in="blur"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
        </defs>
        <motion.circle cx="465" cy="210" r="165" fill="url(#cellGlow)" animate={ambient ? { scale: [1, 1.035, 1] } : undefined} transition={transition}/>
        <motion.circle cx="465" cy="210" r="108" fill="none" stroke="#53e6c2" strokeOpacity=".24" strokeWidth="2" strokeDasharray="3 8" animate={ambient ? { rotate: 360 } : undefined} transition={{ duration: 36, repeat: ambient ? Infinity : 0, ease: 'linear' }}/>
        <circle cx="465" cy="210" r="62" fill="#13273a" stroke="#60d9ff" strokeOpacity=".45"/>
        <circle cx="465" cy="210" r="24" fill="#9b8cff" fillOpacity=".18" stroke="#9b8cff" strokeOpacity=".6"/>
        <path d="M40 34 C165 80 45 128 170 174 S45 268 170 322 S50 392 186 420" fill="none" stroke="url(#strand)" strokeWidth="5" filter="url(#softGlow)"/>
        <path d="M186 34 C61 80 181 128 56 174 S181 268 56 322 S176 392 40 420" fill="none" stroke="url(#strand)" strokeWidth="5" opacity=".7"/>
        {PAIRS.map((y, index) => {
          const wave = Math.sin(index * 1.25);
          const x1 = 106 + wave * 60;
          const x2 = 120 - wave * 60;
          return <motion.line key={y} x1={x1} y1={y} x2={x2} y2={y} stroke={index % 2 ? '#53e6c2' : '#9b8cff'} strokeOpacity=".55" strokeWidth="2" initial={staticMode ? false : { pathLength: 0, opacity: 0 }} animate={{ pathLength: 1, opacity: .55 }} transition={{ duration: .7, delay: index * .045 }}/>
        })}
        <motion.path d="M205 224 C280 170 326 252 386 216 C417 196 432 189 452 198" fill="none" stroke="#60d9ff" strokeOpacity=".38" strokeWidth="2" strokeDasharray="5 8" animate={ambient ? { strokeDashoffset: [0, -52] } : undefined} transition={{ duration: 5, repeat: ambient ? Infinity : 0, ease: 'linear' }}/>
        <g fill="#60d9ff">
          <circle cx="235" cy="210" r="4"/><circle cx="282" cy="213" r="3"/><circle cx="330" cy="231" r="4"/><circle cx="382" cy="218" r="3"/>
        </g>
      </svg>
      <span className="scene-label scene-dna">Illustrative DNA</span>
      <span className="scene-label scene-cell">Cell context</span>
    </div>
  );
}
