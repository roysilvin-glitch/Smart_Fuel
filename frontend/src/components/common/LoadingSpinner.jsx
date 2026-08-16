export default function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center p-8 h-full">
      <div className="relative w-12 h-12">
        <div className="absolute w-full h-full border-4 border-slate-700 rounded-full"></div>
        <div className="absolute w-full h-full border-4 border-cyan-400 rounded-full border-t-transparent animate-spin"></div>
      </div>
    </div>
  );
}
