/**
 * Utilities for validating, normalizing (E.164), and masking Bangladesh phone numbers.
 */

const BD_LOCAL_REGEX = /^01[3-9]\d{8}$/;
const BD_E164_REGEX = /^\+8801[3-9]\d{8}$/;

export function cleanPhoneInput(raw: string): string {
  return raw.replace(/[\s\-()]/g, '').trim();
}

/**
 * Normalize valid Bangladesh numbers (01XXXXXXXXX or +8801XXXXXXXXX or 8801XXXXXXXXX)
 * into E.164 format (+8801XXXXXXXXX). Returns null if invalid.
 */
export function normalizeBangladeshPhoneToE164(raw: string): string | null {
  const cleaned = cleanPhoneInput(raw);

  if (BD_E164_REGEX.test(cleaned)) {
    return cleaned;
  }

  if (BD_LOCAL_REGEX.test(cleaned)) {
    return `+88${cleaned}`;
  }

  if (/^8801[3-9]\d{8}$/.test(cleaned)) {
    return `+${cleaned}`;
  }

  return null;
}

export function isValidBangladeshPhone(raw: string): boolean {
  return normalizeBangladeshPhoneToE164(raw) !== null;
}

/**
 * Mask a phone number so the full digits are never exposed on login/OTP screens.
 * Example: +8801712345678 -> +880 17** ***678
 */
export function maskPhoneNumber(phone: string): string {
  const normalized = normalizeBangladeshPhoneToE164(phone) ?? phone.trim();
  if (normalized.length < 7) {
    return '****';
  }
  const visiblePrefix = normalized.slice(0, 6);
  const visibleSuffix = normalized.slice(-3);
  return `${visiblePrefix}***${visibleSuffix}`;
}
