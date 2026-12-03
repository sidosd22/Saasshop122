/**
 * @license
 * SPDX-License-Identifier: Apache-2.0
 */

import {
  Camera,
  CheckCircle2,
  RefreshCw,
  Search,
  Smartphone,
  Tag,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import React, { useEffect, useRef, useState } from 'react';
import { Html5Qrcode } from 'html5-qrcode';
import { AutoPart } from '../../types';

interface CameraBarcodeScannerModalProps {
  isOpen: boolean;
  onClose: () => void;
  onScanSuccess: (barcodeText: string, matchedPart?: AutoPart) => void;
  parts?: AutoPart[];
  title?: string;
}

export const CameraBarcodeScannerModal: React.FC<CameraBarcodeScannerModalProps> = ({
  isOpen,
  onClose,
  onScanSuccess,
  parts = [],
  title = 'Scanner de Code-barres par Caméra',
}) => {
  const [cameras, setCameras] = useState<Array<{ id: string; label: string }>>([]);
  const [selectedCameraId, setSelectedCameraId] = useState<string>('');
  const [isScanning, setIsScanning] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string>('');
  const [soundEnabled, setSoundEnabled] = useState<boolean>(true);
  const [lastScannedCode, setLastScannedCode] = useState<string>('');
  const [manualInput, setManualInput] = useState<string>('');

  const scannerRef = useRef<Html5Qrcode | null>(null);
  const scannerContainerId = 'camera-barcode-reader-box';

  // Play audio beep on successful barcode read
  const playBeep = () => {
    if (!soundEnabled) return;
    try {
      const audioCtx = new (window.AudioContext || (window as any).webkitAudioContext)();
      const osc = audioCtx.createOscillator();
      const gain = audioCtx.createGain();
      osc.type = 'sine';
      osc.frequency.setValueAtTime(1400, audioCtx.currentTime); // 1400 Hz crisp beep
      gain.gain.setValueAtTime(0.15, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.0001, audioCtx.currentTime + 0.18);
      osc.connect(gain);
      gain.connect(audioCtx.destination);
      osc.start();
      osc.stop(audioCtx.currentTime + 0.18);
    } catch (e) {
      // AudioContext fallback silently
    }
  };

  // Find part matching barcode or OEM
  const findMatchingPart = (code: string): AutoPart | undefined => {
    const clean = code.trim().toLowerCase();
    return parts.find(
      (p) =>
        p.barcode.toLowerCase() === clean ||
        p.referenceOEM.toLowerCase() === clean ||
        p.name.toLowerCase().includes(clean)
    );
  };

  // Trigger scan result
  const handleScanDetected = (codeText: string) => {
    const cleanCode = codeText.trim();
    if (!cleanCode) return;
    setLastScannedCode(cleanCode);
    playBeep();

    const matched = findMatchingPart(cleanCode);
    onScanSuccess(cleanCode, matched);
  };

  // Stop scanner safely
  const stopScanner = async () => {
    if (scannerRef.current) {
      try {
        if (scannerRef.current.isScanning) {
          await scannerRef.current.stop();
        }
        scannerRef.current.clear();
      } catch (err) {
        console.warn('Erreur arrêt scanner:', err);
      }
      scannerRef.current = null;
    }
    setIsScanning(false);
  };

  // Start camera scanner
  const startScanner = async (camId?: string) => {
    await stopScanner();
    setErrorMsg('');

    try {
      const qr = new Html5Qrcode(scannerContainerId);
      scannerRef.current = qr;

      const targetCamera = camId ? { deviceId: { exact: camId } } : { facingMode: 'environment' };

      await qr.start(
        targetCamera,
        {
          fps: 12,
          qrbox: { width: 280, height: 160 },
          aspectRatio: 1.333334,
        },
        (decodedText) => {
          handleScanDetected(decodedText);
        },
        () => {
          // ignore continuous scanning frame misses
        }
      );
      setIsScanning(true);
    } catch (err: any) {
      console.error('Erreur démarrage caméra:', err);
      setErrorMsg(
        "Accès à la caméra restreint ou indisponible. Autorisez l'accès à la caméra ou ouvrez l'application dans un nouvel onglet, ou utilisez l'entrée ci-dessous."
      );
      setIsScanning(false);
    }
  };

  // Load available cameras when modal opens
  useEffect(() => {
    if (!isOpen) {
      stopScanner();
      return;
    }

    setLastScannedCode('');
    setErrorMsg('');

    // Fetch available devices
    Html5Qrcode.getCameras()
      .then((devices) => {
        if (devices && devices.length > 0) {
          setCameras(devices);
          // Prefer back/environment camera if available
          const backCam = devices.find(
            (d) => d.label.toLowerCase().includes('back') || d.label.toLowerCase().includes('arrière') || d.label.toLowerCase().includes('rear')
          );
          const chosenId = backCam ? backCam.id : devices[0].id;
          setSelectedCameraId(chosenId);
          startScanner(chosenId);
        } else {
          startScanner();
        }
      })
      .catch(() => {
        // Fallback start with environment facing mode
        startScanner();
      });

    return () => {
      stopScanner();
    };
  }, [isOpen]);

  if (!isOpen) return null;

  const matchedPart = lastScannedCode ? findMatchingPart(lastScannedCode) : undefined;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-md animate-fade-in overflow-y-auto">
      <div className="bg-[#1e293b] border border-[#334155] rounded-2xl shadow-2xl max-w-xl w-full my-6 overflow-hidden">
        
        {/* Header */}
        <div className="p-5 bg-gradient-to-r from-slate-900 via-blue-950 to-slate-900 border-b border-[#334155] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2.5 bg-blue-500/20 rounded-xl text-blue-400 border border-blue-500/30">
              <Camera className="w-6 h-6 animate-pulse" />
            </div>
            <div>
              <h3 className="font-bold text-base text-slate-100 flex items-center gap-2">
                {title}
              </h3>
              <p className="text-xs text-slate-400">
                Scannez le code-barres ou la référence d'une pièce avec votre smartphone
              </p>
            </div>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setSoundEnabled(!soundEnabled)}
              className="p-2 hover:bg-[#334155] rounded-lg text-slate-300 transition-colors"
              title={soundEnabled ? 'Désactiver le bip' : 'Activer le bip'}
            >
              {soundEnabled ? <Volume2 className="w-5 h-5 text-emerald-400" /> : <VolumeX className="w-5 h-5 text-slate-500" />}
            </button>
            <button
              type="button"
              onClick={() => {
                stopScanner();
                onClose();
              }}
              className="p-2 hover:bg-[#334155] rounded-lg text-slate-300 hover:text-white transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Modal Body */}
        <div className="p-5 space-y-4">
          
          {/* Camera Switcher if multiple devices */}
          {cameras.length > 1 && (
            <div className="flex items-center gap-2 bg-[#0f172a] p-2.5 rounded-xl border border-[#334155]">
              <Smartphone className="w-4 h-4 text-blue-400 shrink-0" />
              <span className="text-xs font-semibold text-slate-300">Caméra :</span>
              <select
                value={selectedCameraId}
                onChange={(e) => {
                  setSelectedCameraId(e.target.value);
                  startScanner(e.target.value);
                }}
                className="flex-1 bg-[#1e293b] text-slate-100 text-xs py-1.5 px-2 rounded-lg border border-[#334155] focus:outline-none focus:border-blue-500"
              >
                {cameras.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.label || `Caméra ${c.id.slice(0, 6)}`}
                  </option>
                ))}
              </select>
              <button
                type="button"
                onClick={() => startScanner(selectedCameraId)}
                className="p-1.5 bg-blue-600 hover:bg-blue-500 text-white rounded-lg"
                title="Relancer le scanner"
              >
                <RefreshCw className="w-3.5 h-3.5" />
              </button>
            </div>
          )}

          {/* Viewfinder Region */}
          <div className="relative bg-[#0f172a] border-2 border-dashed border-blue-500/40 rounded-2xl overflow-hidden min-h-[260px] flex flex-col items-center justify-center">
            <div
              id={scannerContainerId}
              className="w-full overflow-hidden rounded-xl"
            />
            {!isScanning && !errorMsg && (
              <div className="p-6 text-center text-slate-400 text-xs">
                Initialisation de la caméra smartphone en cours...
              </div>
            )}
            {errorMsg && (
              <div className="p-6 text-center space-y-3">
                <div className="text-amber-400 font-bold text-xs">
                  {errorMsg}
                </div>
                <button
                  type="button"
                  onClick={() => startScanner(selectedCameraId)}
                  className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-lg shadow"
                >
                  Réessayer
                </button>
              </div>
            )}
          </div>

          {/* Scanned code feedback card */}
          {lastScannedCode && (
            <div className="bg-emerald-500/10 border border-emerald-500/30 p-3.5 rounded-xl flex items-center justify-between animate-fade-in">
              <div className="flex items-center gap-2.5">
                <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
                <div>
                  <div className="text-[11px] text-emerald-300 font-bold uppercase tracking-wider">
                    Code-barres Scanné avec succès
                  </div>
                  <div className="text-sm font-mono font-extrabold text-white">
                    {lastScannedCode}
                  </div>
                </div>
              </div>
              {matchedPart && (
                <div className="text-right">
                  <span className="text-xs font-bold text-slate-100 block">
                    {matchedPart.name}
                  </span>
                  <span className="text-[11px] font-mono text-blue-400 font-semibold">
                    OEM: {matchedPart.referenceOEM}
                  </span>
                </div>
              )}
            </div>
          )}

          {/* Quick test / Manual scan simulation or entry */}
          <div className="pt-2 border-t border-[#334155]">
            <div className="text-[11px] font-bold uppercase tracking-wider text-slate-400 mb-2 flex items-center gap-1.5">
              <Tag className="w-3.5 h-3.5 text-blue-400" />
              <span>Ou saisie / test rapide d'un code-barres en stock</span>
            </div>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (manualInput.trim()) {
                  handleScanDetected(manualInput.trim());
                  setManualInput('');
                }
              }}
              className="flex gap-2"
            >
              <input
                type="text"
                value={manualInput}
                onChange={(e) => setManualInput(e.target.value)}
                placeholder="Entrez ou simulez un code-barres (ex: 3322937102931, 7701208422)..."
                className="flex-1 bg-[#0f172a] border border-[#334155] rounded-xl px-3 py-2 text-xs font-mono text-slate-100 placeholder-slate-500 focus:outline-none focus:border-blue-500"
              />
              <button
                type="submit"
                className="px-4 py-2 bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs rounded-xl shadow transition-colors flex items-center gap-1.5"
              >
                <Search className="w-3.5 h-3.5" />
                <span>Valider</span>
              </button>
            </form>

            {/* Chips of sample barcodes from stock */}
            {parts.length > 0 && (
              <div className="mt-2.5 flex flex-wrap gap-1.5">
                <span className="text-[10px] text-slate-400 font-semibold self-center mr-1">
                  Exemples de codes-barres stock :
                </span>
                {parts.slice(0, 4).map((p) => (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() => handleScanDetected(p.barcode)}
                    className="px-2 py-0.5 bg-[#0f172a] hover:bg-[#334155] text-slate-300 rounded text-[10px] font-mono border border-[#334155] transition-colors"
                    title={`Tester le scan pour : ${p.name}`}
                  >
                    {p.barcode} ({p.name.slice(0, 15)}...)
                  </button>
                ))}
              </div>
            )}
          </div>

        </div>

        {/* Footer */}
        <div className="p-4 bg-[#0f172a] border-t border-[#334155] flex items-center justify-between text-xs text-slate-400">
          <div>
            Recherche prise en charge : <span className="text-slate-200 font-bold">Code-barres</span>, <span className="text-blue-400 font-bold">Réf OEM</span> ou <span className="text-emerald-400 font-bold">Nom du produit</span>
          </div>
          <button
            type="button"
            onClick={() => {
              stopScanner();
              onClose();
            }}
            className="px-4 py-1.5 bg-[#334155] hover:bg-[#475569] text-slate-200 font-semibold rounded-lg transition-colors"
          >
            Fermer
          </button>
        </div>

      </div>
    </div>
  );
};
