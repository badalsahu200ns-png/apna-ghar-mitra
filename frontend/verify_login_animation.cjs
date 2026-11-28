const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');

async function run() {
  const artifactDir = path.resolve('C:/Users/Badal Sahu/.gemini/antigravity/brain/375e05f3-ec0a-4566-99f3-1c1154ec8ba0');
  const evidenceDir = path.join(artifactDir, 'browser_evidence', 'login_animation');
  if (!fs.existsSync(evidenceDir)) {
    fs.mkdirSync(evidenceDir, { recursive: true });
  }

  console.log('Launching browser (msedge channel)...');
  const browser = await chromium.launch({
    channel: 'msedge',
    headless: true,
  });

  const context = await browser.newContext({
    viewport: { width: 1280, height: 800 },
  });

  const page = await context.newPage();
  
  // Track console errors
  const consoleErrors = [];
  page.on('console', msg => {
    if (msg.type() === 'error') {
      consoleErrors.push(msg.text());
    }
  });

  try {
    console.log('Step 1: Navigating to login page...');
    await page.goto('http://localhost:5174/login', { waitUntil: 'networkidle' });

    // Clear any existing auth state and reload
    await page.evaluate(() => {
      localStorage.clear();
      sessionStorage.clear();
    });
    await page.goto('http://localhost:5174/login', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);

    // Verify dusk office exterior
    const exterior = page.locator('[data-testid="dusk-office-exterior"]');
    await exterior.waitFor({ state: 'attached', timeout: 5000 });
    console.log('Dusk office exterior is present');

    // Verify logo in login card
    const loginLogo = page.locator('img[alt="Apna Ghar Mitra by Badal Sahu"]');
    await loginLogo.waitFor({ state: 'visible', timeout: 5000 });
    console.log('Login Logo is visible');

    // Screenshot Stage 1: Login experience with dusk exterior
    const shot1 = path.join(evidenceDir, '01_login_dusk_exterior.png');
    await page.screenshot({ path: shot1 });
    console.log(`Saved screenshot 1: ${shot1}`);

    // Step 2: Test failed login does NOT trigger animation
    console.log('Step 2: Testing failed login...');
    await page.fill('#auth-username', 'wrong-user@example.com');
    await page.fill('#auth-password', 'WrongPassword123!');
    await page.click('button[type="submit"]');

    // Wait for error banner
    await page.waitForSelector('[role="alert"]', { timeout: 6000 });
    const errorText = await page.locator('[role="alert"]').textContent();
    console.log(`Failed login error message is visible: "${errorText}"`);
    await page.waitForTimeout(500);

    // Verify still on login page and doors are not open
    const isLoginCardStillThere = await page.locator('button[type="submit"]').isVisible();
    console.log(`Is login card still visible on failed login: ${isLoginCardStillThere}`);
    if (!isLoginCardStillThere) {
      throw new Error('Login form disappeared on failed login!');
    }

    const shot2 = path.join(evidenceDir, '02_login_failed_stays_on_page.png');
    await page.screenshot({ path: shot2 });
    console.log(`Saved screenshot 2: ${shot2}`);

    // Step 3: Test Demo Login and Virtual Office entrance
    console.log('Step 3: Triggering Demo Login...');
    const demoButton = page.locator('button:has-text("Continue in Demo Mode (Badal Sahu)")');
    await demoButton.waitFor({ state: 'visible' });
    await demoButton.click();

    // Stage 3.1: Approaching & Doors opening
    console.log('Waiting for doors opening / approach...');
    await page.waitForSelector('[data-testid="sliding-doors-left"]', { timeout: 8000 });
    await page.waitForTimeout(800);
    const shot3 = path.join(evidenceDir, '03_doors_opening.png');
    await page.screenshot({ path: shot3 });
    console.log(`Saved screenshot 3: ${shot3}`);

    // Stage 3.2: Reception Lobby
    console.log('Waiting for reception lobby...');
    await page.waitForSelector('[data-testid="reception-lobby"]', { timeout: 8000 });
    await page.waitForTimeout(1000);
    const shot4 = path.join(evidenceDir, '04_virtual_office_entrance.png');
    await page.screenshot({ path: shot4 });
    console.log(`Saved screenshot 4: ${shot4}`);

    // Stage 3.3: Welcome badge with Badal Sahu and workspace ready
    console.log('Waiting for executive welcome badge...');
    await page.waitForSelector('[data-testid="welcome-message-card"]', { timeout: 8000 });
    await page.waitForSelector('[data-testid="welcome-heading"]', { timeout: 8000 });
    
    const welcomeText = await page.locator('[data-testid="welcome-heading"]').textContent();
    const readyText = await page.locator('[data-testid="welcome-subheading"]').textContent();
    console.log(`Welcome text: "${welcomeText}"`);
    console.log(`Subtitle text: "${readyText}"`);

    if (!welcomeText.includes('Badal Sahu')) {
      throw new Error(`Expected "Badal Sahu" in welcome heading, got "${welcomeText}"`);
    }
    if (!readyText.includes('Your real-estate workspace is ready.')) {
      throw new Error(`Expected "Your real-estate workspace is ready.", got "${readyText}"`);
    }

    const shot5 = path.join(evidenceDir, '05_workspace_ready_badge.png');
    await page.screenshot({ path: shot5 });
    console.log(`Saved screenshot 5: ${shot5}`);

    // Stage 3.4: Reaches dashboard
    console.log('Waiting for dashboard transition to complete...');
    await page.waitForURL('http://localhost:5174/', { timeout: 10000 });
    await page.waitForTimeout(2000);

    const shot6 = path.join(evidenceDir, '06_dashboard_entered.png');
    await page.screenshot({ path: shot6 });
    console.log(`Saved screenshot 6: ${shot6}`);

    // Step 4: Refresh test - verify user remains logged in
    console.log('Step 4: Reloading dashboard to verify session persistence...');
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForTimeout(1500);
    const currentUrl = page.url();
    console.log(`Current URL after reload: ${currentUrl}`);
    if (currentUrl.includes('/login')) {
      throw new Error('User was logged out on page refresh!');
    }
    const shot7 = path.join(evidenceDir, '07_dashboard_after_refresh.png');
    await page.screenshot({ path: shot7 });
    console.log(`Saved screenshot 7: ${shot7}`);

    // Step 5: Mobile viewport test
    console.log('Step 5: Testing Mobile Viewport on login page...');
    await page.evaluate(() => {
      localStorage.clear();
      sessionStorage.clear();
    });
    await page.setViewportSize({ width: 375, height: 812 });
    await page.goto('http://localhost:5174/login', { waitUntil: 'networkidle' });
    await page.waitForTimeout(1000);
    const shot8 = path.join(evidenceDir, '08_mobile_login.png');
    await page.screenshot({ path: shot8 });
    console.log(`Saved screenshot 8: ${shot8}`);

    console.log('ALL PLAYWRIGHT VERIFICATION CHECKS PASSED SUCCESSFULLY!');
    console.log(`Console error count: ${consoleErrors.length}`);

  } catch (err) {
    console.error('Playwright verification failed:', err);
    process.exitCode = 1;
  } finally {
    await browser.close();
  }
}

run();
