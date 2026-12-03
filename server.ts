import express from 'express';
import path from 'path';
import { createServer as createViteServer } from 'vite';
import { GoogleGenAI, Type } from '@google/genai';

const app = express();
const PORT = 3000;

// Body parser with 25MB limit for high-resolution part images
app.use(express.json({ limit: '25mb' }));
app.use(express.urlencoded({ extended: true, limit: '25mb' }));

// Lazy-loaded Gemini client to prevent startup failure if key is injected at runtime
let geminiClient: GoogleGenAI | null = null;
function getGeminiClient(): GoogleGenAI {
  if (!geminiClient) {
    const apiKey = process.env.GEMINI_API_KEY;
    if (!apiKey) {
      throw new Error('GEMINI_API_KEY non configurée dans les variables d\'environnement du serveur.');
    }
    geminiClient = new GoogleGenAI({
      apiKey,
      httpOptions: {
        headers: {
          'User-Agent': 'aistudio-build',
        },
      },
    });
  }
  return geminiClient;
}

// Simple in-memory per-IP rate limiter: the Gemini key is paid, so the AI endpoint must not be open to abuse.
const RATE_WINDOW_MS = 15 * 60 * 1000;
const RATE_MAX_REQUESTS = 30;
const rateBuckets = new Map<string, { count: number; resetAt: number }>();
function rateLimit(req: express.Request, res: express.Response, next: express.NextFunction) {
  const key = req.ip || req.socket.remoteAddress || 'unknown';
  const now = Date.now();
  const bucket = rateBuckets.get(key);
  if (!bucket || bucket.resetAt <= now) {
    rateBuckets.set(key, { count: 1, resetAt: now + RATE_WINDOW_MS });
  } else if (bucket.count >= RATE_MAX_REQUESTS) {
    const retryAfter = Math.ceil((bucket.resetAt - now) / 1000);
    res.setHeader('Retry-After', String(retryAfter));
    return res.status(429).json({ success: false, error: 'Trop de requêtes. Réessayez plus tard.' });
  } else {
    bucket.count += 1;
  }
  if (rateBuckets.size > 10_000) {
    for (const [k, v] of rateBuckets) if (v.resetAt <= now) rateBuckets.delete(k);
  }
  next();
}

const ALLOWED_IMAGE_TYPES = ['image/jpeg', 'image/png', 'image/webp', 'image/heic', 'image/heif'];
const MAX_BASE64_CHARS = 20 * 1024 * 1024; // ~15 MB decoded

// Health check endpoint
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', service: 'Garage Manager DZ Server', timestamp: new Date().toISOString() });
});

// Feature #1: AI Image Search for Auto Parts
app.post('/api/ai/analyze-part-image', rateLimit, async (req, res) => {
  try {
    const { imageBase64, mimeType } = req.body ?? {};

    if (!imageBase64 || typeof imageBase64 !== 'string') {
      return res.status(400).json({ error: 'Image base64 requise pour l\'analyse visuelle.' });
    }
    if (imageBase64.length > MAX_BASE64_CHARS) {
      return res.status(413).json({ error: 'Image trop volumineuse (15 Mo maximum).' });
    }

    // Clean data URL prefix if present
    let rawBase64 = imageBase64;
    let detectedMime: string = typeof mimeType === 'string' ? mimeType : 'image/jpeg';
    if (imageBase64.includes('base64,')) {
      const parts = imageBase64.split('base64,');
      rawBase64 = parts[1];
      const mimeMatch = parts[0].match(/data:(.*?);/);
      if (mimeMatch) {
        detectedMime = mimeMatch[1];
      }
    }
    detectedMime = detectedMime.toLowerCase();
    if (!ALLOWED_IMAGE_TYPES.includes(detectedMime)) {
      return res.status(415).json({ error: 'Format d\'image non supporté (JPEG, PNG, WebP ou HEIC).' });
    }

    const ai = getGeminiClient();

    const promptText = `Tu es un ingénieur expert mondial en pièces de rechange et mécanique automobile, spécialisé dans le parc automobile d'Afrique du Nord (Algérie, Maroc, Tunisie, Égypte) et du Moyen-Orient.
Analyse avec la plus grande précision cette photo de pièce automobile, de son étiquette, ou de sa gravure métallique.

Tâches :
1. Identifie le type précis de la pièce (ex: Débitmètre de masse d'air, Plaquettes de frein avant, Kit d'embrayage avec butée, Amortisseur à gaz avant droit, Injecteur Common Rail, Alternateur 12V 120A, Démarreur, Radiateur de refroidissement, Pompe à eau, Filtre à carburant, Triangle de suspension, Capteur de pression rail, Cardan côté boîte, etc.).
2. Traduis et normalise le nom de la pièce en arabe courant maghrébin/arabe standard (ex: "مقياس تدفق الهواء", "تيل فرامل أمامي", "طاقم دبرياج", "مساعدين أمامية", "بخاخ ديزل", "دينامو").
3. Détecte la marque / équipementier visible ou très probable (ex: Bosch, Valeo, Febi Bilstein, Renault Genuine, PSA Original, Mann Filter, Delphi, Denso, Brembo, Sachs, Luk, Dayco, SKF, Purflux, etc.).
4. Détecte la référence OEM ou référence constructeur gravée ou imprimée si visible (ex: 8200123456, 0281002593, 7701476883, 161859, 03L130277B, 55217899, etc.). Si absente, fournis la référence générique la plus courante.
5. Liste les autres références croisées équivalentes ou références équipementiers concurrents.
6. Énumère les modèles de voitures les plus populaires et leurs motorisations compatibles (priorise le marché Algérie/Maghreb: Renault Symbol / Clio 4 / Megane, Dacia Logan / Sandero / Duster, Peugeot 208 / 301 / Partner / 207, Volkswagen Golf 7 / Caddy / Polo, Hyundai Accent / Tucson / i10, Kia Picanto / Sportage, Toyota Hilux / Yaris, Chevrolet Sail / Aveo, Seat Ibiza, etc.).
7. Définis une liste de 5 à 10 mots-clés de recherche hautement pertinents en français et arabe pour chercher cette pièce dans la base de données.
8. Évalue ton indice de certitude (de 0 à 100).
9. Rédige un court résumé technique (caractéristiques, connectique, nombre de broches ou trous si visible, état apparent).

Réponds STRICTEMENT au format JSON respectant le schéma demandé.`;

    const imagePart = {
      inlineData: {
        mimeType: detectedMime,
        data: rawBase64,
      },
    };

    const response = await ai.models.generateContent({
      model: 'gemini-3.7-flash',
      contents: {
        parts: [imagePart, { text: promptText }],
      },
      config: {
        responseMimeType: 'application/json',
        responseSchema: {
          type: Type.OBJECT,
          properties: {
            partType: { type: Type.STRING, description: 'Type de la pièce identifiée en français' },
            partTypeAr: { type: Type.STRING, description: 'Nom de la pièce en arabe' },
            detectedBrand: { type: Type.STRING, description: 'Marque ou équipementier identifié' },
            oemReference: { type: Type.STRING, description: 'Référence OEM principale gravée ou suggérée' },
            otherReferences: {
              type: Type.ARRAY,
              items: { type: Type.STRING },
              description: 'Références équivalentes, références de remplacement ou codes gravés',
            },
            compatibleVehicles: {
              type: Type.ARRAY,
              items: { type: Type.STRING },
              description: 'Liste des véhicules et motorisations compatibles',
            },
            keywords: {
              type: Type.ARRAY,
              items: { type: Type.STRING },
              description: 'Mots clés optimaux pour le moteur de recherche de pièces',
            },
            summary: { type: Type.STRING, description: 'Résumé technique et conseils de montage' },
            confidence: { type: Type.NUMBER, description: 'Indice de confiance de 0 à 100' },
          },
          required: ['partType', 'detectedBrand', 'oemReference', 'compatibleVehicles', 'keywords', 'confidence'],
        },
      },
    });

    const outputText = response.text || '{}';
    const parsedData = JSON.parse(outputText);

    return res.json({
      success: true,
      analysis: parsedData,
    });
  } catch (err: any) {
    console.error('Erreur lors de l\'analyse d\'image par Gemini:', err);
    return res.status(500).json({
      success: false,
      error: err?.message || 'Erreur interne lors de l\'analyse de la pièce par IA.',
    });
  }
});

// Vite middleware & Static serving
async function startServer() {
  if (process.env.NODE_ENV !== 'production') {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: 'spa',
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), 'dist');
    app.use(express.static(distPath));
    app.get('*', (req, res) => {
      res.sendFile(path.join(distPath, 'index.html'));
    });
  }

  app.listen(PORT, '0.0.0.0', () => {
    console.log(`Garage Manager DZ Server running on port ${PORT}`);
  });
}

startServer().catch((err) => {
  console.error('Échec du démarrage du serveur:', err);
  process.exit(1);
});
