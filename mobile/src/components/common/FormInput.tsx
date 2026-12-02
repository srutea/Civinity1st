import { ComponentRef, forwardRef, ReactNode } from 'react';
import {
  StyleSheet,
  Text,
  TextInput,
  TextInputProps,
  View,
} from 'react-native';

import { COLORS, FONTS, RADII, SPACING } from '../../constants/theme';

export interface FormInputProps extends TextInputProps {
  label: string;
  error?: string;
  helperText?: string;
  required?: boolean;
  leftAddon?: ReactNode;
}

export const FormInput = forwardRef<ComponentRef<typeof TextInput>, FormInputProps>(
  ({ label, error, helperText, required, leftAddon, style, ...rest }, ref) => {
    return (
      <View style={styles.wrapper}>
        <Text style={styles.label}>
          {label}
          {required ? <Text style={styles.requiredMark}> *</Text> : null}
        </Text>

        <View
          style={[
            styles.inputContainer,
            error ? styles.inputContainerError : null,
          ]}
        >
          {leftAddon ? <View style={styles.leftAddon}>{leftAddon}</View> : null}
          <TextInput
            ref={ref}
            placeholderTextColor="#8b7674"
            style={[styles.input, style]}
            accessibilityLabel={label}
            {...rest}
          />
        </View>

        {error ? (
          <Text style={styles.errorText} accessibilityLiveRegion="polite">
            {error}
          </Text>
        ) : helperText ? (
          <Text style={styles.helperText}>{helperText}</Text>
        ) : null}
      </View>
    );
  }
);

FormInput.displayName = 'FormInput';

const styles = StyleSheet.create({
  wrapper: {
    gap: 5,
  },
  label: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 14,
    color: COLORS.chocopie,
  },
  requiredMark: {
    color: COLORS.statusNotVerifiedBg,
  },
  inputContainer: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: COLORS.surface,
    borderWidth: 2,
    borderColor: COLORS.chocopie,
    borderRadius: RADII.md,
    paddingHorizontal: SPACING.sm + 2,
    minHeight: 50,
  },
  inputContainerError: {
    borderColor: COLORS.statusNotVerifiedBg,
    backgroundColor: '#fff7f7',
  },
  leftAddon: {
    marginRight: SPACING.xs,
  },
  input: {
    flex: 1,
    fontFamily: FONTS.body,
    fontSize: 15,
    color: COLORS.chocopie,
    paddingVertical: 10,
  },
  helperText: {
    fontFamily: FONTS.body,
    fontSize: 12,
    color: COLORS.textSecondary,
  },
  errorText: {
    fontFamily: FONTS.bodySemiBold,
    fontSize: 12,
    color: COLORS.statusNotVerifiedBg,
  },
});
