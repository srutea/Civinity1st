import { Ionicons } from '@expo/vector-icons';

import { COLORS } from '../../constants/theme';
import { FormInput } from '../common/FormInput';

interface PhoneNumberInputProps {
  value: string;
  onChangeText: (text: string) => void;
  onBlur?: () => void;
  error?: string;
  label?: string;
  helperText?: string;
}

export function PhoneNumberInput({
  value,
  onChangeText,
  onBlur,
  error,
  label = 'Bangladesh Phone Number',
  helperText = 'Accepts 01XXXXXXXXX or +8801XXXXXXXXX. Used for OTP verification.',
}: PhoneNumberInputProps) {
  return (
    <FormInput
      label={label}
      required
      value={value}
      onChangeText={onChangeText}
      onBlur={onBlur}
      placeholder="017XXXXXXXX or +88017XXXXXXXX"
      keyboardType="phone-pad"
      autoCorrect={false}
      maxLength={17}
      helperText={helperText}
      error={error}
      leftAddon={<Ionicons name="call-outline" size={20} color={COLORS.chocopie} />}
    />
  );
}
