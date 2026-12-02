import { Ionicons } from '@expo/vector-icons';

import { COLORS } from '../../constants/theme';
import { IdentityType } from '../../types/auth';
import { IDENTITY_VALIDATION_RULES } from '../../utils/validation';
import { FormInput } from '../common/FormInput';

interface IdentityNumberInputProps {
  identityType: IdentityType;
  value: string;
  onChangeText: (text: string) => void;
  onBlur?: () => void;
  error?: string;
}

export function IdentityNumberInput({
  identityType,
  value,
  onChangeText,
  onBlur,
  error,
}: IdentityNumberInputProps) {
  const rule = IDENTITY_VALIDATION_RULES[identityType];

  return (
    <FormInput
      label={`${rule.label} Number`}
      required
      value={value}
      onChangeText={onChangeText}
      onBlur={() => {
        const trimmed = value.trim();
        if (trimmed !== value) {
          onChangeText(trimmed);
        }
        onBlur?.();
      }}
      placeholder={
        identityType === 'NID' ? 'e.g. 1234567890' : 'e.g. 20012691234567890'
      }
      keyboardType={identityType === 'NID' ? 'number-pad' : 'default'}
      autoCapitalize="characters"
      autoCorrect={false}
      maxLength={rule.maxLength + 4}
      helperText={rule.helperText}
      error={error}
      leftAddon={<Ionicons name="id-card-outline" size={20} color={COLORS.chocopie} />}
    />
  );
}
