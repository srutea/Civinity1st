import { ComponentRef, useRef, useState } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';

interface OTPInputProps {
  value: string;
  onChange: (otp: string) => void;
  error?: string;
  disabled?: boolean;
}

const OTP_LENGTH = 6;
type OTPKeyPressEvent = Parameters<NonNullable<TextInputProps['onKeyPress']>>[0];

export function OTPInput({ value, onChange, error, disabled = false }: OTPInputProps) {
  const inputRefs = useRef<(ComponentRef<typeof TextInput> | null)[]>([]);
  const [focusedIndex, setFocusedIndex] = useState<number | null>(null);

  const digits = Array.from({ length: OTP_LENGTH }, (_, idx) => value[idx] ?? '');

  const handleChangeAt = (index: number, rawText: string) => {
    const cleaned = rawText.replace(/\D/g, '');

    // Handle 6-digit paste (either directly into first box or mid-input)
    if (cleaned.length > 1) {
      const pasted = cleaned.slice(0, OTP_LENGTH);
      onChange(pasted);
      const nextFocus = Math.min(pasted.length, OTP_LENGTH - 1);
      inputRefs.current[nextFocus]?.focus();
      return;
    }

    const nextDigits = [...digits];
    nextDigits[index] = cleaned;
    const joined = nextDigits.join('').slice(0, OTP_LENGTH);
    onChange(joined);

    if (cleaned && index < OTP_LENGTH - 1) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyPress = (index: number, event: OTPKeyPressEvent) => {
    if (event.nativeEvent.key === 'Backspace') {
      if (!digits[index] && index > 0) {
        const nextDigits = [...digits];
        nextDigits[index - 1] = '';
        onChange(nextDigits.join(''));
        inputRefs.current[index - 1]?.focus();
      }
    }
  };

  return (
    <View style={styles.wrapper}>
      <Text style={styles.label}>6-Digit OTP Code</Text>
      <View style={styles.boxRow}>
        {digits.map((digit, index) => {
          const isFocused = focusedIndex === index;
          return (
            <TextInput
              key={index}
              ref={(el) => {
                inputRefs.current[index] = el;
              }}
              value={digit}
              onChangeText={(text) => handleChangeAt(index, text)}
              onKeyPress={(e) => handleKeyPress(index, e)}
              onFocus={() => setFocusedIndex(index)}
              onBlur={() => setFocusedIndex(null)}
              editable={!disabled}
              keyboardType="number-pad"
              textContentType="oneTimeCode"
              autoComplete="sms-otp"
              maxLength={OTP_LENGTH}
              selectTextOnFocus
              accessibilityLabel={`OTP digit ${index + 1}`}
              style={[
                styles.box,
                isFocused && styles.boxFocused,
                digit ? styles.boxFilled : null,
                error ? styles.boxError : null,
              ]}
            />
          );
        })}
      </View>
      {error ? <Text style={styles.errorText}>{error}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    gap: SPACING.xs,
  },
  label: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  boxRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    gap: 8,
  },
  box: {
    flex: 1,
    height: 56,
    borderRadius: RADII.md,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    backgroundColor: COLORS.surface,
    textAlign: 'center',
    fontFamily: FONTS.headingOswald,
    fontSize: 22,
    color: COLORS.chocopie,
  },
  boxFocused: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestBlush,
  },
  boxFilled: {
    borderColor: COLORS.pinterestRed,
    backgroundColor: COLORS.pinterestTint,
  },
  boxError: {
    borderColor: COLORS.statusNotVerifiedBg,
    backgroundColor: '#fff7f7',
  },
  errorText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.statusNotVerifiedBg,
  },
});
