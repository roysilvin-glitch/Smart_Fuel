import { motion } from "framer-motion";
import { cn } from "../../utils/cn";
import { Inbox } from "lucide-react";

export default function EmptyState({ 
  icon: Icon = Inbox, 
  title = "No Data Found", 
  message = "There is no data to display here.", 
  action, 
  className 
}) {
  return (
    <div className={cn("flex flex-col items-center justify-center p-8 h-full min-h-[300px] text-center", className)}>
      <motion.div 
        initial={{ opacity: 0, scale: 0.9 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ duration: 0.3 }}
        className="mb-4 text-slate-500 dark:text-slate-400 opacity-60"
      >
        <Icon size={48} strokeWidth={1.5} />
      </motion.div>
      <motion.h3 
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.1 }}
        className="text-lg font-medium text-slate-800 dark:text-slate-200 mb-2"
      >
        {title}
      </motion.h3>
      <motion.p 
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3, delay: 0.2 }}
        className="text-slate-500 dark:text-slate-400 text-sm max-w-sm mb-6"
      >
        {message}
      </motion.p>
      {action && (
        <motion.div
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.3, delay: 0.3 }}
        >
          {action}
        </motion.div>
      )}
    </div>
  );
}
