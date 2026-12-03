import React, { useState, useRef, useEffect } from 'react';
import {
  Camera,
  Upload,
  X,
  Sparkles,
  Loader2,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Search,
  Tag,
  Car,
  Layers,
  FileText,
  ShieldCheck,
} from 'lucide-react';
import { PartVisualAnalysisResult } from '../../types';
import { analyzePartImageWithAI } from '../../lib/firebase';

interface ImageSearchModalProps {
  isOpen: boolean;
  onClose: () => void;
  onApplySearch: (query: string, matchedOEM?: string) => void;
}

export const ImageSearchModal: React.FC<ImageSearchModalProps> = ({
  isOpen,
  onClose,
  onApplySearch,
}) => {
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [mimeType, setMimeType] = useState<string>('image/jpeg');
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [analysisResult, setAnalysisResult] = useState<PartVisualAnalysisResult | null>(null);

  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);

  // Stop camera stream when modal closes or unmounts
  const stopCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    setIsCameraActive(false);
  };

  useEffect(() => {
    if (!isOpen) {
      stopCamera();
      setSelectedImage(null);
      setAnalysisResult(null);
      setError(null);
    }
  }, [isOpen]);

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setMimeType(file.type || 'image/jpeg');
    const reader = new FileReader();
    reader.onload = (ev) => {
      const base64 = ev.target?.result as string;
      setSelectedImage(base64);
      setAnalysisResult(null);
      setError(null);
      stopCamera();
    };
    reader.readAsDataURL(file);
  };

  const startCamera = async () => {
    try {
      setError(null);
      setSelectedImage(null);
      setAnalysisResult(null);
      setIsCameraActive(true);

      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: 'environment' } },
        audio: false,
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.play();
      }
    } catch (err: any) {
      console.error('Camera access error:', err);
      setIsCameraActive(false);
      setError('Impossible d\'accéder à la caméra. Veuillez autoriser l\'accès ou importer un fichier.');
    }
  };

  const capturePhoto = () => {
    if (!videoRef.current) return;
    const canvas = document.createElement('canvas');
    canvas.width = videoRef.current.videoWidth || 640;
    canvas.height = videoRef.current.videoHeight || 480;
    const ctx = canvas.getContext('2d');
    if (ctx) {
      ctx.drawImage(videoRef.current, 0, 0, canvas.width, canvas.height);
      const dataUrl = canvas.toDataURL('image/jpeg', 0.85);
      setSelectedImage(dataUrl);
      setMimeType('image/jpeg');
      stopCamera();
    }
  };

  const runAnalysis = async () => {
    if (!selectedImage) return;

    setIsAnalyzing(true);
    setError(null);

    try {
      const result = await analyzePartImageWithAI(selectedImage, mimeType);
      setAnalysisResult(result);
    } catch (err: any) {
      console.error('Visual analysis failed:', err);
      setError(err?.message || 'Erreur lors de l\'analyse par Gemini Vision.');
    } finally {
      setIsAnalyzing(false);
    }
  };

  const handleApply = (searchTerm: string, oem?: string) => {
    onApplySearch(searchTerm, oem);
    onClose();
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/80 backdrop-blur-sm animate-fade-in">
      <div className="bg-[#1e293b] border border-blue-500/40 rounded-2xl w-full max-w-2xl max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
        
        {/* Modal Header */}
        <div className="flex items-center justify-between p-4 md:p-5 border-b border-[#334155] bg-gradient-to-r from-blue-950/60 to-slate-900">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-blue-500/20 border border-blue-500/30 flex items-center justify-center text-blue-400">
              <Sparkles className="w-5 h-5 animate-pulse" />
            </div>
            <div>
              <h2 className="text-base md:text-lg font-extrabold text-white flex items-center gap-2">
                <span>Recherche Visuelle par IA (Gemini Vision)</span>
              </h2>
              <p className="text-xs text-slate-400">
                Prenez en photo une pièce, une étiquette ou une gravure OEM pour trouver les offres en direct.
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 text-slate-400 hover:text-white rounded-lg hover:bg-slate-800 transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Body */}
        <div className="p-4 md:p-6 overflow-y-auto space-y-5 flex-1 custom-scrollbar">
          
          {error && (
            <div className="p-3.5 bg-red-500/10 border border-red-500/30 rounded-xl flex items-start gap-3 text-red-400 text-xs">
              <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {/* Camera Viewport */}
          {isCameraActive && (
            <div className="relative bg-black rounded-xl overflow-hidden aspect-video border border-blue-500/50 shadow-inner flex items-center justify-center">
              <video ref={videoRef} autoPlay playsInline className="w-full h-full object-cover" />
              <div className="absolute bottom-4 flex items-center gap-3">
                <button
                  type="button"
                  onClick={capturePhoto}
                  className="px-5 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-bold rounded-xl shadow-lg flex items-center gap-2 transition-all transform active:scale-95"
                >
                  <Camera className="w-4 h-4" />
                  <span>Capturer la photo</span>
                </button>
                <button
                  type="button"
                  onClick={stopCamera}
                  className="px-4 py-2.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-xl border border-slate-600 transition-all"
                >
                  Annuler
                </button>
              </div>
            </div>
          )}

          {/* Image Upload / Capture Section */}
          {!isCameraActive && !selectedImage && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <button
                type="button"
                onClick={() => fileInputRef.current?.click()}
                className="p-6 border-2 border-dashed border-slate-700 hover:border-blue-500/60 rounded-xl bg-slate-900/50 hover:bg-blue-500/5 flex flex-col items-center justify-center gap-3 text-center transition-all group"
              >
                <div className="w-12 h-12 rounded-full bg-blue-500/10 group-hover:bg-blue-500/20 text-blue-400 flex items-center justify-center transition-colors">
                  <Upload className="w-6 h-6" />
                </div>
                <div>
                  <span className="text-xs font-bold text-slate-200 group-hover:text-blue-400 block">
                    Importer une photo de la pièce
                  </span>
                  <span className="text-[11px] text-slate-500 mt-1 block">JPG, PNG, WebP (Max 20 Mo)</span>
                </div>
              </button>

              <button
                type="button"
                onClick={startCamera}
                className="p-6 border-2 border-dashed border-slate-700 hover:border-emerald-500/60 rounded-xl bg-slate-900/50 hover:bg-emerald-500/5 flex flex-col items-center justify-center gap-3 text-center transition-all group"
              >
                <div className="w-12 h-12 rounded-full bg-emerald-500/10 group-hover:bg-emerald-500/20 text-emerald-400 flex items-center justify-center transition-colors">
                  <Camera className="w-6 h-6" />
                </div>
                <div>
                  <span className="text-xs font-bold text-slate-200 group-hover:text-emerald-400 block">
                    Prendre une photo en direct
                  </span>
                  <span className="text-[11px] text-slate-500 mt-1 block">Webcam / Caméra Smartphone</span>
                </div>
              </button>

              <input
                ref={fileInputRef}
                type="file"
                accept="image/*"
                className="hidden"
                onChange={handleFileChange}
              />
            </div>
          )}

          {/* Selected Image Preview & Action */}
          {selectedImage && !isCameraActive && (
            <div className="space-y-4">
              <div className="flex flex-col sm:flex-row items-center gap-4 bg-slate-900/60 p-3 rounded-xl border border-slate-700">
                <div className="relative w-full sm:w-36 h-36 rounded-lg overflow-hidden border border-slate-700 bg-black shrink-0">
                  <img
                    src={selectedImage}
                    alt="Pièce auto sélectionnée"
                    className="w-full h-full object-contain"
                  />
                </div>

                <div className="flex-1 space-y-2 text-center sm:text-left w-full">
                  <div className="text-xs font-semibold text-slate-300">
                    Photo prête pour l'analyse d'identification
                  </div>
                  <p className="text-[11px] text-slate-500">
                    Gemini Vision scannera la géométrie, les logos de marques, les gravures OEM et les connecteurs.
                  </p>

                  <div className="flex flex-wrap items-center gap-2 pt-1 justify-center sm:justify-start">
                    <button
                      type="button"
                      disabled={isAnalyzing}
                      onClick={runAnalysis}
                      className="px-4 py-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-bold text-xs rounded-lg shadow-md flex items-center gap-2 disabled:opacity-50 transition-all cursor-pointer"
                    >
                      {isAnalyzing ? (
                        <>
                          <Loader2 className="w-3.5 h-3.5 animate-spin" />
                          <span>Analyse IA en cours...</span>
                        </>
                      ) : (
                        <>
                          <Sparkles className="w-3.5 h-3.5 text-amber-300" />
                          <span>Lancer l'analyse IA</span>
                        </>
                      )}
                    </button>

                    <button
                      type="button"
                      disabled={isAnalyzing}
                      onClick={() => {
                        setSelectedImage(null);
                        setAnalysisResult(null);
                      }}
                      className="px-3 py-2 bg-slate-800 hover:bg-slate-700 text-slate-400 hover:text-slate-200 text-xs font-semibold rounded-lg border border-slate-700 transition-colors"
                    >
                      Changer de photo
                    </button>
                  </div>
                </div>
              </div>

              {/* Analysis Results Display */}
              {analysisResult && (
                <div className="bg-gradient-to-br from-[#0f172a] to-blue-950/40 p-4.5 rounded-xl border border-blue-500/40 space-y-4 animate-fade-in">
                  <div className="flex items-center justify-between border-b border-blue-500/20 pb-3">
                    <div className="flex items-center gap-2">
                      <ShieldCheck className="w-4 h-4 text-emerald-400" />
                      <span className="text-xs font-extrabold text-white">Résultats de la Détection IA</span>
                    </div>
                    <div className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-emerald-500/20 border border-emerald-500/40 text-[10px] font-bold text-emerald-300">
                      <span>Confiance : {analysisResult.confidence}%</span>
                    </div>
                  </div>

                  {/* Main Identified Info */}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800 space-y-1">
                      <div className="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">
                        Pièce Identifiée
                      </div>
                      <div className="text-xs font-bold text-white flex items-center justify-between">
                        <span>{analysisResult.partType}</span>
                        {analysisResult.partTypeAr && (
                          <span className="text-[11px] text-cyan-300 font-arabic">
                            {analysisResult.partTypeAr}
                          </span>
                        )}
                      </div>
                    </div>

                    <div className="bg-slate-900/80 p-3 rounded-lg border border-slate-800 space-y-1">
                      <div className="text-[10px] text-slate-400 uppercase tracking-wider font-semibold">
                        Marque & Réf OEM Détectée
                      </div>
                      <div className="text-xs font-bold text-amber-300 flex items-center justify-between">
                        <span>{analysisResult.detectedBrand || 'Générique'}</span>
                        <span className="font-mono text-blue-400 bg-blue-500/10 px-1.5 py-0.5 rounded text-[11px] border border-blue-500/20">
                          {analysisResult.oemReference || 'N/A'}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Compatible Vehicles */}
                  {analysisResult.compatibleVehicles && analysisResult.compatibleVehicles.length > 0 && (
                    <div className="space-y-1.5">
                      <div className="text-[10px] text-slate-400 font-semibold flex items-center gap-1.5">
                        <Car className="w-3 h-3 text-cyan-400" />
                        <span>Véhicules Compatibles Reconnus :</span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {analysisResult.compatibleVehicles.map((veh, i) => (
                          <span
                            key={i}
                            className="text-[10px] bg-slate-800/90 text-slate-200 px-2 py-0.5 rounded border border-slate-700"
                          >
                            {veh}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Summary & Technical Notes */}
                  {analysisResult.summary && (
                    <div className="text-xs text-slate-300 bg-slate-900/50 p-2.5 rounded-lg border border-slate-800/80 leading-relaxed">
                      <span className="font-semibold text-slate-400">Note Technique : </span>
                      {analysisResult.summary}
                    </div>
                  )}

                  {/* Quick Action Matching Buttons */}
                  <div className="pt-2 flex flex-col sm:flex-row items-center gap-2">
                    {analysisResult.oemReference && (
                      <button
                        type="button"
                        onClick={() => handleApply(analysisResult.oemReference, analysisResult.oemReference)}
                        className="w-full sm:w-auto flex-1 px-4 py-2.5 bg-blue-600 hover:bg-blue-500 text-white text-xs font-extrabold rounded-xl shadow-lg flex items-center justify-center gap-2 transition-all cursor-pointer"
                      >
                        <Search className="w-3.5 h-3.5" />
                        <span>Filtrer par Réf OEM ({analysisResult.oemReference})</span>
                      </button>
                    )}

                    <button
                      type="button"
                      onClick={() => handleApply(analysisResult.partType, analysisResult.oemReference)}
                      className="w-full sm:w-auto flex-1 px-4 py-2.5 bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-extrabold rounded-xl shadow-lg flex items-center justify-center gap-2 transition-all cursor-pointer"
                    >
                      <Layers className="w-3.5 h-3.5" />
                      <span>Rechercher toutes les offres "{analysisResult.partType}"</span>
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

        </div>

        {/* Modal Footer */}
        <div className="p-3 md:p-4 border-t border-[#334155] bg-slate-900/90 flex items-center justify-between">
          <div className="text-[11px] text-slate-500 flex items-center gap-1.5">
            <span className="w-2 h-2 rounded-full bg-emerald-400" />
            <span>Moteur d'inspection visuelle actif</span>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="px-4 py-2 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold rounded-lg transition-colors cursor-pointer"
          >
            Fermer
          </button>
        </div>

      </div>
    </div>
  );
};
