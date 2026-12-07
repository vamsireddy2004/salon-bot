import makeWASocket, {
  useMultiFileAuthState,
  DisconnectReason
} from '@whiskeysockets/baileys';
import qrcode from 'qrcode-terminal';
import pino from 'pino';
import axios from 'axios';
import path from 'path';
import { fileURLToPath } from 'url';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const BOT_API_URL = 'http://127.0.0.1:8000/test-chat';

process.on('uncaughtException', (err) => {
  if (err.message?.includes('Bad MAC') || err.message?.includes('Key used already')) return;
  console.log('⚠️ Notice:', err.message);
});
process.on('unhandledRejection', (err) => {
  if (err?.message?.includes('Bad MAC') || err?.message?.includes('Key used already')) return;
  console.log('⚠️ Notice:', err?.message || err);
});

let isConnecting = false;

async function startWhatsAppBridge() {
  if (isConnecting) return;
  isConnecting = true;

  try {
    const authPath = path.join(__dirname, 'auth_info_baileys');
    const { state, saveCreds } = await useMultiFileAuthState(authPath);

    const sock = makeWASocket({
      auth: state,
      logger: pino({ level: 'silent' }),
      printQRInTerminal: false
    });

    sock.ev.on('creds.update', saveCreds);

    sock.ev.on('connection.update', (update) => {
      const { connection, lastDisconnect, qr } = update;

      if (qr) {
        console.log('\n======================================================');
        console.log('📱 SCAN THIS QR CODE IN WHATSAPP TO CONNECT:');
        console.log('======================================================\n');
        qrcode.generate(qr, { small: true });
      }

      if (connection === 'close') {
        isConnecting = false;
        const statusCode = lastDisconnect?.error?.output?.statusCode;
        const shouldReconnect = statusCode !== DisconnectReason.loggedOut;
        console.log(`⚠️ Connection closed (code: ${statusCode}). Reconnecting in 3s...`);
        if (shouldReconnect) {
          setTimeout(startWhatsAppBridge, 3000);
        } else {
          console.log('❌ Logged out. Delete auth_info_baileys to reconnect.');
        }
      } else if (connection === 'open') {
        isConnecting = false;
        console.log('\n🎉 ================================================');
        console.log('✅ WhatsApp Bridge Connected Successfully!');
        console.log('   ✂️ Toni&Guy Essensuals Rajahmundry Bot is LIVE!');
        console.log('================================================\n');
      }
    });

    async function handleUserInteraction(senderJid, text) {
      if (!text || !senderJid) return;
      const customerPhone = 'whatsapp:+' + senderJid.replace('@s.whatsapp.net', '').replace('@lid', '');
      console.log(`📩 Incoming from ${customerPhone}: "${text}"`);

      try {
        const response = await axios.post(BOT_API_URL, {
          phone: customerPhone,
          message: text
        });

        const reply = response.data?.reply;
        if (reply) {
          console.log(`📤 Sending reply to ${customerPhone}...`);
          await sock.sendMessage(senderJid, { text: reply });
        }
      } catch (err) {
        console.error('❌ Error communicating with Python Salon Bot:', err.message);
      }
    }

    sock.ev.on('messages.upsert', async ({ messages, type }) => {
      if (type !== 'notify') return;

      for (const msg of messages) {
        try {
          if (msg.key.remoteJid === 'status@broadcast' || msg.key.fromMe) continue;

          const senderJid = msg.key.remoteJid;
          const text =
            msg.message?.conversation ||
            msg.message?.extendedTextMessage?.text ||
            msg.message?.imageMessage?.caption ||
            '';

          if (!text.trim()) continue;
          await handleUserInteraction(senderJid, text);
        } catch (e) {
          console.error('Error handling message:', e.message);
        }
      }
    });
  } catch (err) {
    console.error('Bridge startup error:', err.message);
    isConnecting = false;
    setTimeout(startWhatsAppBridge, 3000);
  }
}

startWhatsAppBridge();
