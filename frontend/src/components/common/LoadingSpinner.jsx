import { motion } from "framer-motion";
import { cn } from "../../utils/cn";

export default function LoadingSpinner({ text = "Loading...", className }) {
  return (
    <div className={cn("flex flex-col items-center justify-center p-8 h-full min-h-[200px]", className)}>
      <motion.div 
        className="relative w-12 h-12 mb-4"
        animate={{ rotate: 360 }}
        transition={{ repeat: Infinity, duration: 1, ease: "linear" }}
      >
        <span className="absolute w-full h-full border-4 border-slate-700/30 dark:border-slate-300/30 rounded-full"></span>
        <span className="absolute w-full h-full border-4 border-cyan-500 rounded-full border-t-transparent"></span>
      </motion.div>
      {text && (
        <motion.p 
          className="text-slate-400 dark:text-slate-500 font-medium tracking-wide animate-pulse"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          {text}
        </motion.p>
      )}
    </div>
  );
}
