export const TEST_ACCOUNTS = {
  apiBaseUrl: process.env.PLAYWRIGHT_API_URL || 'http://127.0.0.1:8000/api',
  customer: {
    username: process.env.WANGS_TEST_CUSTOMER_USER || '',
    password: process.env.WANGS_TEST_CUSTOMER_PASS || '',
  },
  seller: {
    username: process.env.WANGS_TEST_SELLER_USER || '',
    password: process.env.WANGS_TEST_SELLER_PASS || '',
  },
  admin: {
    username: process.env.WANGS_TEST_ADMIN_USER || '',
    password: process.env.WANGS_TEST_ADMIN_PASS || '',
  },
};

export function hasCreds(role) {
  const acct = TEST_ACCOUNTS[role];
  return Boolean(acct && acct.username && acct.password);
}
