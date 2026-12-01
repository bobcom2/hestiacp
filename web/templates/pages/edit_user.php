<!-- Begin toolbar -->
<div class="toolbar">
	<div class="toolbar-inner">
		<div class="toolbar-buttons">
			<a class="button button-secondary button-back js-button-back" href="/list/user/">
				<i class="fas fa-arrow-left icon-blue"></i><?= tohtml( _("Back")) ?>
			</a>
			<?php
				if (($_SESSION['userContext'] === 'admin') && ($_SESSION['look'] === '' ) && ($_SESSION['user'] !== $v_username)) {
					$ssh_key_url = "/list/key/?user=".htmlentities($_GET['user'])."&token=".$_SESSION['token']."";
					$log_url = "/list/log/?user=".htmlentities($_GET['user'])."&token=".$_SESSION['token']."";
					$keys_url = "/list/access-key/?user=".htmlentities($_GET['user'])."&token=".$_SESSION['token']."";
				}else{
					$ssh_key_url = "/list/key/";
					$log_url = "/list/log/";
					$keys_url = "/list/access-key/";
				}
			?>
			<a href="<?= tohtml($ssh_key_url) ?>" class="button button-secondary js-button-create" title="<?= tohtml( _("Manage SSH Keys")) ?>">
				<i class="fas fa-key icon-orange"></i><?= tohtml( _("Manage SSH Keys")) ?>
			</a>
			<?php if ($_SESSION["userContext"] == "admin" || ($_SESSION["userContext"] !== "admin" && $_SESSION["POLICY_USER_VIEW_LOGS"] !== "no")) { ?>
				<a href="<?= tohtml($log_url) ?>" class="button button-secondary js-button-create" title="<?= tohtml( _("Logs")) ?>">
					<i class="fas fa-clock-rotate-left icon-maroon"></i><?= tohtml( _("Logs")) ?>
				</a>
			<?php } ?>
			<?php
				$api_status = (!empty($_SESSION['API_SYSTEM']) && is_numeric($_SESSION['API_SYSTEM'])) ? $_SESSION['API_SYSTEM'] : 0;
				if (($v_username == $_SESSION['ROOT_USER'] && $api_status > 0) || ($v_username != $_SESSION['ROOT_USER'] && $api_status > 1)) { ?>
				<a href="<?= tohtml($keys_url) ?>" class="button button-secondary js-button-create" title="<?= tohtml( _("Access Keys")) ?>">
					<i class="fas fa-key icon-purple"></i><?= tohtml( _("Access Keys")) ?>
				</a>
			<?php } ?>
		</div>
		<div class="toolbar-buttons">
			<button type="submit" class="button" form="main-form">
				<i class="fas fa-floppy-disk icon-purple"></i><?= tohtml( _("Save")) ?>
			</button>
		</div>
	</div>
</div>
<!-- End toolbar -->

<div class="container">

	<form
		x-data="{
			loginDisabled: <?= tohtml($v_login_disabled === "yes" ? "true" : "false") ?>,
			useIpAllowList: <?= tohtml($v_login_use_iplist === "yes" ? "true" : "false") ?>,
			showAdvanced: false,
		}"
		id="main-form"
		method="post"
		name="v_edit_user"
		class="<?= tohtml($v_status) ?>"
	>
		<input type="hidden" name="token" value="<?= tohtml($_SESSION["token"]) ?>">
		<input type="hidden" name="save" value="save">

		<div class="form-container">
			<h1 class="u-mb20"><?= tohtml( _("Edit User")) ?></h1>
			<?php show_alert_message($_SESSION); ?>
			<div class="u-mb10">
				<label for="v_user" class="form-label"><?= tohtml( _("Username")) ?></label>
				<input type="text" class="form-control" name="v_user" id="v_user" value="<?= tohtml(trim($v_username, "'")) ?>" disabled required>
				<input type="hidden" name="v_username" value="<?= tohtml(trim($v_username, "'")) ?>">
			</div>
			<?php if ($_SESSION["userContext"] === "admin" && in_array("mailcraft", explode(",", $_SESSION["WEBMAIL_SYSTEM"] ?? ""))) { ?>
				<?php
					exec(HESTIA_CMD . "v-list-mailcraft-accounts " . \Hestiacp\quoteshellarg\quoteshellarg(trim($v_username, "'")), $mailcraft_here, $mailcraft_code);
					exec(HESTIA_CMD . "v-list-mailcraft-accounts " . "", $mailcraft_above, $mailcraft_code);
					$v_mailcraft_accounts = explode(" ", trim($mailcraft_here[0] ?? "default"))[0];
					$v_mailcraft_above = (explode(" ", trim($mailcraft_above[0] ?? "default no"))[1] ?? "no") == "yes";
				?>
				<div class="u-mb10">
					<label for="v_mailcraft_accounts" class="form-label"><?= tohtml( _("Personal accounts in MailCraft (this user's mail domains)")) ?></label>
					<select class="form-select" name="v_mailcraft_accounts" id="v_mailcraft_accounts">
						<option value="default" <?= $v_mailcraft_accounts == "default" ? "selected" : "" ?>><?= tohtml($v_mailcraft_above ? _("Default (allowed)") : _("Default (not allowed)")) ?></option>
						<option value="yes" <?= $v_mailcraft_accounts == "yes" ? "selected" : "" ?>><?= tohtml( _("Allowed")) ?></option>
						<option value="no" <?= $v_mailcraft_accounts == "no" ? "selected" : "" ?>><?= tohtml( _("Not allowed")) ?></option>
					</select>
				</div>
			<?php } ?>
			<div class="u-mb10">
				<label for="v_name" class="form-label"><?= tohtml( _("Contact Name")) ?></label>
				<input type="text" class="form-control" name="v_name" id="v_name" value="<?= tohtml(trim($v_name, "'")) ?>" <?php if (($_SESSION['userContext'] !=='admin' ) && ($_SESSION['POLICY_USER_EDIT_DETAILS'] !=='yes' )) { echo 'disabled' ; }?> required>
				<?php if (($_SESSION['userContext'] !== 'admin') && ($_SESSION['POLICY_USER_EDIT_DETAILS'] !== 'yes')) { ?>
					<input type="hidden" name="v_name" value="<?= tohtml(trim($v_name, "'")) ?>">
				<?php } ?>
			</div>
			<div class="u-mb10">
				<label for="v_email" class="form-label"><?= tohtml( _("Email")) ?></label>
				<input type="email" class="form-control" name="v_email" id="v_email" value="<?= tohtml(trim($v_email, "'")) ?>" <?php if (($_SESSION['userContext'] !=='admin' ) && ($_SESSION['POLICY_USER_EDIT_DETAILS'] !=='yes' )) { echo 'disabled' ; }?> required>
				<?php if (($_SESSION['userContext'] !== 'admin') && ($_SESSION['POLICY_USER_EDIT_DETAILS'] !== 'yes')) { ?>
					<input type="hidden" name="v_email" value="<?= tohtml(trim($v_email, "'")) ?>">
				<?php } ?>
			</div>
			<div class="u-mb10">
				<label for="v_password" class="form-label">
					<?= tohtml( _("Password")) ?>
					<button type="button" title="<?= tohtml( _("Generate")) ?>" class="u-unstyled-button u-ml5 js-generate-password">
						<i class="fas fa-arrows-rotate icon-green"></i>
					</button>
				</label>
				<div class="u-pos-relative u-mb10">
					<input type="text" class="form-control js-password-input" name="v_password" id="v_password" value="<?= tohtml(trim($v_password, "'")) ?>">
					<div class="password-meter">
						<meter max="4" class="password-meter-input js-password-meter"></meter>
					</div>
				</div>
			</div>
			<div id="password-details" class="u-mb20">
				<?php require $_SERVER["HESTIA"] . "/web/templates/includes/password-requirements.php"; ?>
				<?php if ($_SESSION["userContext"] === "admin") { ?>
					<div class="form-check">
						<input x-model="loginDisabled" class="form-check-input" type="checkbox" name="v_login_disabled" id="v_login_disabled">
						<label for="v_login_disabled">
							<?= tohtml( _("Do not allow user to log in to Control Panel")) ?>
						</label>
					</div>
				<?php } ?>
				<div x-cloak x-show="!loginDisabled" id="password-options">
					<div class="form-check">
						<input class="form-check-input" type="checkbox" name="v_twofa" id="v_twofa" <?php if (!empty($v_twofa)) echo 'checked' ?>>
						<label for="v_twofa">
							<?= tohtml( _("Enable two-factor authentication")) ?>
						</label>
					</div>
					<?php if (!empty($v_twofa)) { ?>
						<p class="u-mb10"><?= tohtml( _("Account Recovery Code") . ": " . $v_twofa) ?></p>
						<p class="u-mb10"><?= tohtml( _("Please scan the code below in your 2FA application")) ?>:</p>
						<div class="u-mb10">
							<img class="qr-code" src="<?= tohtml($v_qrcode) ?>" alt="<?= tohtml( _("2FA QR Code")) ?>">
						</div>
					<?php } ?>
					<div class="form-check">
						<input class="form-check-input" type="checkbox" name="v_twofa_email" id="v_twofa_email" <?php if (($v_twofa_email ?? "no") === "yes") echo 'checked' ?>>
						<label for="v_twofa_email">
							<?= tohtml( _("Enable two-factor authentication by email (a login code is sent to the contact email address)")) ?>
						</label>
					</div>
				</div>
				<div x-cloak x-show="!loginDisabled" id="password-options-ip">
					<div class="form-check">
						<input x-model="useIpAllowList" class="form-check-input" type="checkbox" name="v_login_use_iplist" id="v_login_use_iplist">
						<label for="v_login_use_iplist">
							<?= tohtml( _("Use IP address allow list for login attempts")) ?>
						</label>
					</div>
				</div>
				<div x-cloak x-show="useIpAllowList" id="ip-allowlist" class="u-mt10">
					<input type="text" class="form-control" name="v_login_allowed_ips" value="<?= tohtml(trim($v_login_allowed_ips, "'")) ?>" placeholder="<?= tohtml( _("For example")) ?>: 127.0.0.1,192.168.1.100">
				</div>
			</div>
			<div class="u-mb10">
				<label for="v_language" class="form-label"><?= tohtml( _("Language")) ?></label>
				<select class="form-select" name="v_language" id="v_language" required>
					<?php
						foreach ($languages as $key => $value) {
							echo "\n\t\t\t\t\t\t\t\t\t<option value=\"".$key."\"";
							$skey = "'".$key."'";
							if (( $key == $v_language ) || ( $skey == $v_language)){
								echo 'selected' ;
							}
							if (( $key == detect_user_language() ) && (empty($v_language))){
								echo 'selected' ;
							}
							echo ">".htmlentities($value)."</option>\n";
						}
					?>
				</select>
			</div>
			<?php if ($v_username != $_SESSION["ROOT_USER"] && $_SESSION["userContext"] === "admin" && $_SESSION["user"] != $v_username): ?>
				<div class="u-mb10">
					<label for="v_role" class="form-label"><?= tohtml( _("Role")) ?></label>
					<select class="form-select" name="v_role" id="v_role" required>
						<option value="user"><?= tohtml( _("User")) ?></option>
						<option value="admin" <?= tohtml($v_role == "admin" ? "selected" : "") ?>><?= tohtml( _("Administrator")) ?></option>
						<option value="dns-cluster" <?= tohtml($v_role == "dns-cluster" ? "selected" : "") ?>><?= tohtml( _("DNS Sync User")) ?></option>
					</select>
				</div>
			<?php endif; ?>
			<?php if ($_SESSION["POLICY_USER_CHANGE_THEME"] !== "no") { ?>
			<div class="u-mb10">
				<label for="v_user_theme" class="form-label"><?= tohtml( _("Theme")) ?></label>
				<select class="form-select" name="v_user_theme" id="v_user_theme">
					<?php
						foreach ($themes as $key => $value) {
							echo "\t\t\t\t<option value=\"".$value."\"";
							if ((!empty($_SESSION['userTheme'])) && ( $value == $v_user_theme )) {
								echo ' selected' ;
							}
							if ((empty($v_user_theme) && (!empty($_SESSION['THEME']))) && ( $value == $_SESSION['THEME'] )) {
								echo ' selected' ;
							}
							echo ">".$value."</option>\n";
						}
					?>
				</select>
			</div>
			<?php } ?>
				<div class="u-mb10">
					<label for="v_sort_order" class="form-label"><?= tohtml( _("Default List Sort Order")) ?></label>
					<select class="form-select" name="v_sort_order" id="v_sort_order">
						<option value='date' <?php if ($v_sort_order === 'date') echo 'selected' ?>><?= tohtml( _("Date")) ?></option>
						<option value='name' <?php if ($v_sort_order === 'name') echo 'selected' ?>><?= tohtml( _("Name")) ?></option>
					</select>
				</div>
			<?php if (!empty($v_alerts) && is_array($v_alerts)) { ?>
				<div class="u-mb20" id="email-alerts">
					<p class="form-label u-mb5"><?= tohtml( _("Email alerts")) ?></p>
					<p class="hint u-mb10"><?= tohtml( _("Sent to the contact email address, only when something is wrong.")) ?></p>
					<input type="hidden" name="v_alerts_form" value="1">
					<?php
						$alert_labels = [
							"CERTS" => _("Certificates expiring (or failing to renew)"),
							"BACKUPS" => _("Backups not made (over 36 hours old)"),
							"QUOTA" => _("Disk quota over 90% used"),
							"WEBSITES" => _("Websites down"),
						];
						if (($v_alerts["ROLE"] ?? "") === "admin") {
							$alert_labels += [
								"SERVER_DISK" => _("Server: disk space"),
								"SERVER_MEMORY" => _("Server: memory and swap"),
								"SERVER_SERVICES" => _("Server: stopped or failed services"),
								"SERVER_FIREWALL" => _("Server: firewall and CrowdSec"),
								"SERVER_UPDATES" => _("Server: security updates and pending reboot"),
								"SERVER_IP" => _("Server: public IP address changed"),
								"SERVER_MAILQ" => _("Server: mail queue backing up"),
								"ALL_USERS" => _("A copy of every user's problems"),
							];
						}
						foreach ($alert_labels as $key => $label) {
							if (!isset($v_alerts[$key])) {
								continue;
							}
							$id = "v_alert_" . strtolower($key);
					?>
						<div class="form-check">
							<input class="form-check-input" type="checkbox" name="<?= $id ?>" id="<?= $id ?>" <?php if ($v_alerts[$key] === "yes") echo "checked" ?>>
							<label for="<?= $id ?>"><?= tohtml($label) ?></label>
						</div>
					<?php } ?>
					<div class="u-mt10">
						<label for="v_alert_interval" class="form-label"><?= tohtml( _("Send a problem that is still there again after")) ?></label>
						<select class="form-select" name="v_alert_interval" id="v_alert_interval">
							<?php
								$alert_intervals = ["1" => _("1 hour"), "3" => _("3 hours"), "6" => _("6 hours"), "12" => _("12 hours"), "24" => _("1 day"), "72" => _("3 days"), "168" => _("1 week")];
								foreach ($alert_intervals as $hours => $label) {
							?>
								<option value="<?= $hours ?>" <?php if (($v_alerts["INTERVAL"] ?? "") === (string) $hours) echo "selected" ?>><?= tohtml($label) ?></option>
							<?php } ?>
						</select>
						<p class="hint u-mt5"><?= tohtml( _("A new problem is sent at the next hourly check.")) ?></p>
					</div>
					<?php if (($v_alerts["ROLE"] ?? "") === "admin") { ?>
						<div class="u-mt10">
							<label for="v_alert_ignore_units" class="form-label"><?= tohtml( _("Ignore these failed services")) ?></label>
							<input type="text" class="form-control" name="v_alert_ignore_units" id="v_alert_ignore_units" value="<?= tohtml($v_alerts["IGNORE_UNITS"] ?? "") ?>" placeholder="unbound.service systemd-quotacheck.service">
						</div>
					<?php } ?>
				</div>
			<?php } ?>
			<?php if ($_SESSION['userContext'] === 'admin') { ?>
				<div class="u-mb20">
					<label for="v_package" class="form-label"><?= tohtml( _("Package")) ?></label>
					<select class="form-select" name="v_package" id="v_package" required>
						<?php
							foreach ($packages as $key => $value) {
								echo "\n\t\t\t\t\t\t\t\t\t<option value=\"".htmlentities($key)."\"";
								$skey = "'".$key."'";
								if (( $key == $v_package ) || ( $skey == $v_package)){
									echo 'selected' ;
								}
								echo ">".htmlentities($key)."</option>\n";
							}
						?>
					</select>
				</div>
				<div class="u-mb20">
					<button x-on:click="showAdvanced = !showAdvanced" type="button" class="button button-secondary">
						<?= tohtml( _("Advanced Options")) ?>
					</button>
				</div>
				<div x-cloak x-show="showAdvanced">
					<div class="u-mb10">
						<label for="v_shell" class="form-label"><?= tohtml( _("SSH Access")) ?></label>
						<select class="form-select" name="v_shell" id="v_shell">
							<?php
								foreach ($shells as $key => $value) {
									echo "\t\t\t\t<option value=\"".htmlentities($value)."\"";
									$svalue = "'".$value."'";
									if (( $value == $v_shell ) || ($svalue == $v_shell )){
										echo 'selected' ;
									}
									echo ">".htmlentities($value)."</option>\n";
								}
							?>
						</select>
					</div>
					<div class="u-mb10">
						<label for="v_phpcli" class="form-label"><?= tohtml( _("PHP CLI Version")) ?></label>
						<select class="form-select" name="v_phpcli" id="v_phpcli">
							<?php
								foreach ($php_versions as $key => $value) {
									$php = explode('-',$value);
									echo "\t\t\t\t<option value=\"".$value."\"";
									$svalue = "'".$value."'";
									if ((!empty($v_phpcli)) && ( $value == $v_phpcli ) || ($svalue == $v_phpcli)){
										echo ' selected' ;
									}
									if ((empty($v_phpcli)) && ($value == DEFAULT_PHP_VERSION)){
										echo ' selected' ;
									}
									echo ">".htmlentities($value)."</option>\n";
								}
							?>
						</select>
					</div>
					<?php if ((isset($_SESSION['DNS_SYSTEM'])) && (!empty($_SESSION['DNS_SYSTEM']))) { ?>
						<p class="form-label u-mb10"><?= tohtml( _("Default Name Servers")) ?></p>
						<div class="u-mb5">
							<input type="text" class="form-control" name="v_ns1" value="<?= tohtml(trim($v_ns1, "'")) ?>">
						</div>
						<div class="u-mb5">
							<input type="text" class="form-control" name="v_ns2" value="<?= tohtml(trim($v_ns2, "'")) ?>">
						</div>
						<?php require $_SERVER["HESTIA"] . "/web/templates/includes/extra-ns-fields.php"; ?>
						<button type="button" class="form-link u-mt20 js-add-ns" <?php if ($v_ns8) echo 'style="display:none;"'; ?>>
							<?= tohtml( _("Add Name Server")) ?>
						</button>
					<?php } ?>
				</div>
			<?php } ?>
		</div>

	</form>

</div>
