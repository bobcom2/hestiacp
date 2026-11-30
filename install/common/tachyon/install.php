<?php
/**
 * Initial Tachyon configuration for Hestia.
 *
 * Usage: php install.php ADMIN_LOGIN ADMIN_PANEL_KEY ADMIN_PASSWORD BACKEND_PORT
 *
 * Tachyon is a SnappyMail successor: classes moved from RainLoop\ to Tachyon\
 * and from SnappyMail\ to Tachyon\Util\ (the old names still work via shims).
 */

$_ENV["TACHYON_INCLUDE_AS_API"] = true;
require_once "/var/lib/tachyon/index.php";

$oConfig = \Tachyon\Api::Config();

// Change default login data / key
$oConfig->Set("security", "admin_login", $argv[1]);
$oConfig->Set("security", "admin_panel_key", $argv[2]);
$oConfig->SetPassword(new \Tachyon\Util\SensitiveString($argv[3]));

// Contacts: Tachyon needs no database server, keep its default local storage
$oConfig->Set("contacts", "enable", "On");
$oConfig->Set("contacts", "allow_sync", "On");

// Plugins (best effort: a missing package must not abort the install)
$oConfig->Set("plugins", "enable", "On");

function hestia_tachyon_plugin(string $name, bool $enable): void {
	try {
		if (!\Tachyon\Util\Repository::installPackage("plugin", $name)) {
			fwrite(STDERR, "WARNING: Could not install Tachyon plugin {$name}\n");
			return;
		}
		if ($enable && !\Tachyon\Util\Repository::enablePackage($name)) {
			fwrite(STDERR, "WARNING: Could not enable Tachyon plugin {$name}\n");
		}
	} catch (\Throwable $e) {
		fwrite(STDERR, "WARNING: Tachyon plugin {$name}: " . $e->getMessage() . "\n");
	}
}

hestia_tachyon_plugin("change-password", true);
hestia_tachyon_plugin("change-password-hestia", false);
hestia_tachyon_plugin("add-x-originating-ip-header", true);

$sFile = APP_PRIVATE_DATA . "configs/plugin-change-password.json";
if (!file_exists($sFile)) {
	@mkdir(dirname($sFile), 0700, true);
	file_put_contents(
		$sFile,
		json_encode(
			[
				"plugin" => [
					"pass_min_length" => 8,
					"pass_min_strength" => 60,
					"driver_hestia_enabled" => true,
					"driver_hestia_allowed_emails" => "*",
					"hestia_host" => gethostname(),
					"hestia_port" => (int) $argv[4], // $BACKEND_PORT
				],
			],
			JSON_PRETTY_PRINT,
		),
	);
}

$sFile = APP_PRIVATE_DATA . "configs/plugin-add-x-originating-ip-header.json";
if (!file_exists($sFile)) {
	@mkdir(dirname($sFile), 0700, true);
	file_put_contents($sFile, json_encode(["plugin" => ["check_proxy" => true]], JSON_PRETTY_PRINT));
}

$oConfig->Save();

// Log in with the full address against the local IMAP/SMTP server
$sFile = APP_PRIVATE_DATA . "domains/hestia.json";
$sDefault = APP_PRIVATE_DATA . "domains/default.json";
if (!file_exists($sFile) && file_exists($sDefault)) {
	$config = json_decode(file_get_contents($sDefault), true);
	$config["IMAP"]["shortLogin"] = true;
	$config["SMTP"]["shortLogin"] = true;
	file_put_contents($sFile, json_encode($config, JSON_PRETTY_PRINT));
}
