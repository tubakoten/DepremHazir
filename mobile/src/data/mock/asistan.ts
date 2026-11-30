import type { AsistanCevap } from '../types';

/**
 * Demo asistan: anahtar kelimeye göre hazır cevap. Canlı AI yok.
 * Gerçekte: backend /asistan/sor → Gemini + AFAD belgeleriyle RAG, kaynak gösteren cevap.
 */
type Kayit = { anahtar: string[]; cevap: string; kaynak: string };

const KAYITLAR: Kayit[] = [
  {
    anahtar: ['çanta', 'canta', 'deprem çantası', 'afet çantası', 'malzeme'],
    cevap:
      'Afet çantanızda en az 3 gün yetecek su ve uzun ömürlü yiyecek, el feneri ve yedek pil, düdük, ilk yardım malzemesi, düzenli kullandığınız ilaçlar, önemli belgelerin kopyaları ve hava şartlarına uygun giysi/battaniye bulunsun. Çantayı kolay ulaşılır bir yerde tutun ve yılda en az bir kez kontrol edin.',
    kaynak: 'Afet ve acil durum çantası',
  },
  {
    anahtar: ['sarsıntı', 'deprem anında', 'deprem sırasında', 'ne yapmalı', 'çök kapan tutun'],
    cevap:
      'Sarsıntı sırasında: ÇÖK — KAPAN — TUTUN. Sağlam bir masanın yanında çökün, başınızı ve boynunuzu koruyun, sarsıntı bitene kadar tutunun. Merdiven ve asansörü kullanmayın, pencere ve devrilebilecek eşyalardan uzak durun. Sarsıntı bitince gaz, su ve elektriği kapatıp binadan sakin şekilde çıkın.',
    kaynak: 'Deprem anında yapılacaklar',
  },
  {
    anahtar: ['sabitle', 'dolap', 'eşya', 'ev hazırlığı', 'evde'],
    cevap:
      'Devrilebilecek dolap, kitaplık ve beyaz eşyaları duvara sabitleyin; ağır eşyaları alt raflara koyun. Yatakların yanına devrilebilecek eşya koymayın. Gaz, su ve elektrik vanalarının yerini evdeki herkes bilsin.',
    kaynak: 'Deprem öncesi çevre hazırlığı',
  },
  {
    anahtar: ['toplanma', 'buluşma', 'nereye', 'alan'],
    cevap:
      'Hane olarak bir buluşma noktası belirleyin ve herkes bu yere nasıl gideceğini bilsin. Mahallenize en yakın toplanma alanını Harita sekmesinden görebilirsiniz. Telefon hatları yoğun olabileceği için şehir dışındaki bir yakınınızı ortak iletişim kişisi seçin.',
    kaynak: 'Aile afet planı',
  },
];

const VARSAYILAN: AsistanCevap = {
  cevap:
    'Bu demo sürümde yalnızca birkaç hazır konuya cevap verebiliyorum: afet çantası, deprem anında yapılacaklar, ev hazırlığı ve buluşma noktası. Gerçek sürümde sorularınız AFAD kaynaklarına dayanarak, kaynak gösterilerek cevaplanacak.',
  kaynaklar: [],
  demo: true,
};

export function mockCevap(soru: string): AsistanCevap {
  const q = soru.toLocaleLowerCase('tr');
  const k = KAYITLAR.find((x) => x.anahtar.some((a) => q.includes(a)));
  if (!k) return VARSAYILAN;
  return { cevap: k.cevap, kaynaklar: [{ baslik: k.kaynak, kurum: 'AFAD' }], demo: true };
}

export const ORNEK_SORULAR = [
  'Deprem çantasına ne koymalıyım?',
  'Deprem anında ne yapmalıyım?',
  'Evde neleri sabitlemeliyim?',
  'Buluşma noktasını nasıl seçerim?',
];
