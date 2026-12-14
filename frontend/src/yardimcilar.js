import { useEffect, useRef, useState } from "react";

/** Her `aralikMs` milisaniyede yenilenen "şimdi" değeri (canlı sayaçlar için). */
export function useSimdi(aralikMs = 1000) {
  const [simdi, setSimdi] = useState(Date.now());
  useEffect(() => {
    const id = setInterval(() => setSimdi(Date.now()), aralikMs);
    return () => clearInterval(id);
  }, [aralikMs]);
  return simdi;
}

/** Bir fonksiyonu belirli aralıklarla çağırır; sekme gizliyken durur. */
export function useYoklama(fn, aralikMs, bagimliliklar = []) {
  const fnRef = useRef(fn);
  fnRef.current = fn;
  useEffect(() => {
    let iptal = false;
    const calistir = () => !iptal && !document.hidden && fnRef.current();
    calistir();
    const id = setInterval(calistir, aralikMs);
    document.addEventListener("visibilitychange", calistir);
    return () => {
      iptal = true;
      clearInterval(id);
      document.removeEventListener("visibilitychange", calistir);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [aralikMs, ...bagimliliklar]);
}

/** Geliş zamanından bu yana geçen tam dakika. `kayma`: sunucu saati − tarayıcı saati (ms). */
export function beklemeDk(gelisIso, simdiMs, kayma = 0) {
  const fark = simdiMs + kayma - new Date(gelisIso).getTime();
  return fark <= 0 ? 0 : Math.floor(fark / 60000);
}

export function sureMetni(dk) {
  if (dk < 60) return `${dk} dk`;
  const s = Math.floor(dk / 60);
  const d = dk % 60;
  return d ? `${s} sa ${d} dk` : `${s} sa`;
}

const saatBicimi = new Intl.DateTimeFormat("tr-TR", { hour: "2-digit", minute: "2-digit" });
const tarihSaatBicimi = new Intl.DateTimeFormat("tr-TR", {
  day: "2-digit",
  month: "2-digit",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  second: "2-digit",
});

export const saat = (iso) => (iso ? saatBicimi.format(new Date(iso)) : "—");
export const tarihSaat = (iso) => (iso ? tarihSaatBicimi.format(new Date(iso)) : "—");

/** Form değerini sayıya çevirir; virgüllü ondalığı da kabul eder. Boşsa undefined (alan gönderilmez → "zorunludur"). */
export function sayiyaCevir(deger) {
  if (deger === "" || deger === null || deger === undefined) return undefined;
  const metin = String(deger).trim().replace(",", ".");
  if (metin === "") return undefined;
  const sayi = Number(metin);
  return Number.isFinite(sayi) ? sayi : metin; // geçersizse metni gönder, backend reddetsin
}
