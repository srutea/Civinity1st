import { Image, StyleSheet, View } from 'react-native';

import { COLORS } from '../../constants/theme';

interface CitizenLogoProps {
  size?: 'sm' | 'lg';
}

export function CitizenLogo({ size = 'lg' }: CitizenLogoProps) {
  const boxSize = size === 'lg' ? 124 : 48;
  const radius = size === 'lg' ? 24 : 12;

  return (
    <View
      style={[
        styles.wrapper,
        {
          width: boxSize,
          height: boxSize,
          borderRadius: radius,
        },
      ]}
      accessibilityLabel="Civinity emblem"
    >
      <Image
        source={require('../../../assets/civinity-logo.png')}
        style={{
          width: '100%',
          height: '100%',
          borderRadius: radius,
        }}
        resizeMode="contain"
      />
    </View>
  );
}

const styles = StyleSheet.create({
  wrapper: {
    backgroundColor: COLORS.white,
    overflow: 'hidden',
    alignItems: 'center',
    justifyContent: 'center',
  },
});
