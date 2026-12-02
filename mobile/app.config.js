module.exports = ({ config }) => {
  if (process.env.GITHUB_PAGES === 'true') {
    return {
      ...config,
      experiments: {
        ...(config.experiments || {}),
        baseUrl: '/Civinity1st',
      },
    };
  }
  return config;
};
