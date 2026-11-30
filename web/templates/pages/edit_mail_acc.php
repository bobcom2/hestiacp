<!-- Begin toolbar -->
<div class="toolbar">
	<div class="toolbar-inner">
		<div class="toolbar-buttons">
			<a class="button button-secondary button-back js-button-back" href="/list/mail/?<?= tohtml(http_build_query(["domain" => trim($v_domain, "'"), "token" => $_SESSION["token"]])) ?>">
				<i class="fas fa-arrow-left icon-blue"></i><?= tohtml( _("Back")) ?>
			</a>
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
			hasAutoReply: <?= tohtml($v_autoreply == "yes" ? "true" : "false") ?>
		}"
		id="main-form"
		name="v_edit_mail_acc"
		method="post"
		class="<?= tohtml($v_status) ?>"
	>
		<input type="hidden" name="token" value="<?= tohtml($_SESSION["token"]) ?>">
		<input type="hidden" name="save" value="save">

		<div class="form-container form-container-wide">
			<h1 class="u-mb20"><?= tohtml( _("Edit Mail Account")) ?></h1>
			<?php show_alert_message($_SESSION); ?>
			<div class="sidebar-right-grid">
				<div class="sidebar-right-grid-content">
					<div class="u-mb10">
						<label for="v_email" class="form-label"><?= tohtml( _("Account")) ?></label>
						<input type="text" class="form-control" name="v_email" id="v_email" value="<?= tohtml($_GET["account"] . "@" . $_GET["domain"]) ?>" disabled>
						<input type="hidden" name="v_domain" value="<?= tohtml(trim($v_domain, "'")) ?>">
						<input type="hidden" name="v_account" value="<?= tohtml(trim($v_account, "'")) ?>" class="js-account-input">
					</div>
					<div class="u-mb10">
						<input type="hidden" name="v_name_present" value="1">
						<label for="v_name" class="form-label">
							<?= tohtml( _("Name")) ?> <span class="optional">(<?= tohtml( _("whose mailbox it is, in the organization's contact list")) ?>)</span>
						</label>
						<input type="text" class="form-control" name="v_name" id="v_name" maxlength="100" value="<?= tohtml($v_name ?? "") ?>">
					</div>
					<div class="form-check u-mb10">
						<input class="form-check-input" type="checkbox" name="v_listed" id="v_listed" <?php if (($v_listed ?? "yes") != "no") echo "checked"; ?>>
						<label for="v_listed"><?= tohtml( _("Show in the organization's contact list")) ?></label>
					</div>
					<div class="form-check u-mb10">
						<input class="form-check-input" type="checkbox" name="v_from_name" id="v_from_name" <?php if (($v_from_name ?? "no") == "yes") echo "checked"; ?>>
						<label for="v_from_name"><?= tohtml( _("Send mail under this name (the From name, in MailCraft)")) ?></label>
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
					<p class="u-mb10"><?= tohtml( _("Your password must have at least")) ?>:</p>
					<ul class="u-list-bulleted u-mb20">
						<li><?= tohtml( _("8 characters long")) ?></li>
						<li><?= tohtml( _("1 uppercase & 1 lowercase character")) ?></li>
						<li><?= tohtml( _("1 number")) ?></li>
					</ul>
					<?php if ($_SESSION["userContext"] === "admin" && in_array("mailcraft", explode(",", $_SESSION["WEBMAIL_SYSTEM"] ?? ""))) { ?>
						<?php
							exec(HESTIA_CMD . "v-list-mailcraft-accounts " . $user . " " . \Hestiacp\quoteshellarg\quoteshellarg($v_domain) . " " . \Hestiacp\quoteshellarg\quoteshellarg($v_account), $mailcraft_here, $mailcraft_code);
							exec(HESTIA_CMD . "v-list-mailcraft-accounts " . $user . " " . \Hestiacp\quoteshellarg\quoteshellarg($v_domain), $mailcraft_above, $mailcraft_code);
							$v_mailcraft_accounts = explode(" ", trim($mailcraft_here[0] ?? "default"))[0];
							$v_mailcraft_above = (explode(" ", trim($mailcraft_above[0] ?? "default no"))[1] ?? "no") == "yes";
						?>
						<div class="u-mb10">
							<label for="v_mailcraft_accounts" class="form-label"><?= tohtml( _("Personal accounts in MailCraft (this mailbox)")) ?></label>
							<select class="form-select" name="v_mailcraft_accounts" id="v_mailcraft_accounts">
								<option value="default" <?= $v_mailcraft_accounts == "default" ? "selected" : "" ?>><?= tohtml($v_mailcraft_above ? _("Default (allowed)") : _("Default (not allowed)")) ?></option>
								<option value="yes" <?= $v_mailcraft_accounts == "yes" ? "selected" : "" ?>><?= tohtml( _("Allowed")) ?></option>
								<option value="no" <?= $v_mailcraft_accounts == "no" ? "selected" : "" ?>><?= tohtml( _("Not allowed")) ?></option>
							</select>
						</div>
					<?php } ?>
					<div class="u-mb10">
						<label for="v_send_email" class="form-label">
							<?= tohtml( _("Email login credentials to:")) ?>
						</label>
						<input type="email" class="form-control" name="v_send_email" id="v_send_email" value="<?= tohtml(trim($v_send_email, "'")) ?>">
					</div>
					<div class="u-mb10">
						<label for="v_quota" class="form-label">
							<?= tohtml( _("Quota")) ?> <span class="optional">(<?= tohtml( _("in MB")) ?>)</span>
						</label>
						<div class="u-pos-relative">
							<input type="text" class="form-control" name="v_quota" id="v_quota" value="<?php if (!empty($v_quota)) {echo htmlentities(trim($v_quota, "'"));} else { echo "0"; } ?>">
							<button type="button" class="unlimited-toggle js-unlimited-toggle" title="<?= tohtml( _("Unlimited")) ?>">
								<i class="fas fa-infinity"></i>
							</button>
						</div>
					</div>
					<div class="u-mb10">
						<label for="v_aliases" class="form-label">
							<?= tohtml( _("Aliases")) ?> <span class="optional">(<?= tohtml( _("Use local-part without domain name")) ?>)</span>
						</label>
						<textarea class="form-control" name="v_aliases" id="v_aliases"><?= tohtml(trim($v_aliases, "'")) ?></textarea>
					</div>
					<div class="form-check">
						<input class="form-check-input js-discard-all-mail" type="checkbox" name="v_blackhole" id="v_blackhole" <?php if ($v_blackhole == 'yes') echo 'checked' ?>>
						<label for="v_blackhole">
							<?= tohtml( _("Discard all mail")) ?>
						</label>
					</div>
					<div class="form-check <?php if ($v_blackhole == 'yes') { echo 'u-hidden'; } ?>">
						<input class="form-check-input js-do-not-store-checkbox" type="checkbox" name="v_fwd_only" id="v_fwd_for" <?php if ($v_fwd_only == 'yes') echo 'checked' ?>>
						<label for="v_fwd_for">
							<?= tohtml( _("Do not store forwarded mail")) ?>
						</label>
					</div>
					<div class="u-mb10">
						<label for="v_fwd" class="form-label">
							<?= tohtml( _("Forward to")) ?> <span class="optional">(<?= tohtml( _("one or more email addresses")) ?>)</span>
						</label>
						<textarea class="form-control js-forward-to-textarea" name="v_fwd" id="v_fwd" <?php if ($v_blackhole == 'yes') echo "disabled"; ?>><?= tohtml(trim($v_fwd, "'")) ?></textarea>
					</div>
					<div class="form-check u-mb10">
						<input x-model="hasAutoReply" class="form-check-input" type="checkbox" name="v_autoreply" id="v_autoreply">
						<label for="v_autoreply">
							<?= tohtml( _("Auto Reply")) ?>
						</label>
					</div>
					<div x-cloak x-show="hasAutoReply" id="autoreplytable">
						<div class="u-mb10">
							<label for="v_autoreply_message" class="form-label"><?= tohtml( _("Message")) ?></label>
							<textarea class="form-control" name="v_autoreply_message" id="v_autoreply_message"><?= tohtml(trim($v_autoreply_message, "'")) ?></textarea>
						</div>
					</div>
					<div class="u-mb20">
						<label for="v_rate" class="form-label">
							<?= tohtml( _("Rate Limit")) ?> <span class="optional">(<?= tohtml( _("email / hour")) ?>)</span>
						</label>
						<input type="text" class="form-control" name="v_rate" id="v_rate" value="<?= tohtml(trim($v_rate, "'")) ?>" <?php if ($_SESSION['userContext'] != "admin"){ echo "disabled"; }?>>
					</div>
					<?php if (!empty($v_share_accounts) && count($v_share_accounts) > 1) { ?>
						<div class="u-mb20">
							<input type="hidden" name="v_share_present" value="1">
							<p class="form-label u-mb5">
								<?= tohtml( _("Shared with")) ?> <span class="optional">(<?= tohtml( _("other accounts that may use this mailbox")) ?>)</span>
							</p>
							<?php foreach ($v_share_accounts as $share_account) {
								if ($share_account == $v_account) continue;
								$share_level = $v_shares[$share_account]["LEVEL"] ?? "none";
								$share_send = ($v_shares[$share_account]["SEND"] ?? "no") == "yes";
								$share_id = "v_share_" . md5($share_account);
							?>
								<div class="u-mb5" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
									<label for="<?= $share_id ?>" style="flex:1 1 170px;overflow-wrap:anywhere;margin:0;"><?= tohtml($share_account . "@" . $v_domain) ?></label>
									<select class="form-select" style="flex:0 1 190px;" name="v_share_level[<?= tohtml($share_account) ?>]" id="<?= $share_id ?>">
										<option value="none" <?php if ($share_level == "none") echo "selected"; ?>><?= tohtml( _("No access")) ?></option>
										<option value="read" <?php if ($share_level == "read") echo "selected"; ?>><?= tohtml( _("Read only")) ?></option>
										<option value="manage" <?php if ($share_level == "manage") echo "selected"; ?>><?= tohtml( _("Read and manage")) ?></option>
									</select>
									<div class="form-check" style="margin:0;">
										<input class="form-check-input" type="checkbox" name="v_share_send[<?= tohtml($share_account) ?>]" id="<?= $share_id ?>_send" <?php if ($share_send) echo "checked"; ?>>
										<label for="<?= $share_id ?>_send"><?= tohtml( _("Send as")) ?></label>
									</div>
								</div>
							<?php } ?>
						</div>
					<?php } ?>
					<?php if (!empty($v_share_accounts) && count($v_share_accounts) > 1) { ?>
						<div class="u-mb20">
							<input type="hidden" name="v_fshare_present" value="1">
							<p class="form-label u-mb5">
								<?= tohtml( _("Shared folders")) ?> <span class="optional">(<?= tohtml( _("one folder and what is in it, without the rest of the mailbox")) ?>)</span>
							</p>
							<?php foreach ($v_folder_shares ?? [] as $share) {
								$share_id = "v_fshare_" . md5($share["FOLDER"] . "\n" . $share["ACCOUNT"]);
							?>
								<div class="u-mb5" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
									<label for="<?= $share_id ?>" style="flex:1 1 170px;overflow-wrap:anywhere;margin:0;"><b><?= tohtml($share["FOLDER"]) ?></b> &rarr; <?= tohtml($share["ACCOUNT"] . "@" . $v_domain) ?></label>
									<select class="form-select" style="flex:0 1 190px;" name="v_fshare_level[<?= md5($share["FOLDER"] . "\n" . $share["ACCOUNT"]) ?>]" id="<?= $share_id ?>">
										<option value="none"><?= tohtml( _("Stop sharing")) ?></option>
										<option value="read" <?php if ($share["LEVEL"] == "read") echo "selected"; ?>><?= tohtml( _("Read only")) ?></option>
										<option value="manage" <?php if ($share["LEVEL"] == "manage") echo "selected"; ?>><?= tohtml( _("Read and manage")) ?></option>
									</select>
								</div>
							<?php } ?>
							<?php if (true) { ?>
								<div class="u-mb5">
									<input type="text" class="form-control" name="v_fshare_create" maxlength="200" value="<?= tohtml($fshare_created ?? "") ?>" placeholder="<?= tohtml( _("New folder (made in this mailbox on the server)")) ?>" aria-label="<?= tohtml( _("New folder")) ?>">
								</div>
								<div class="u-mb5" style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
									<select class="form-select" style="flex:1 1 150px;" name="v_fshare_new_folder" aria-label="<?= tohtml( _("Folder to share")) ?>">
										<option value=""><?= tohtml( _("Share a folder (or the new one)")) ?>&hellip;</option>
										<?php foreach ($v_share_folders ?? [] as $share_folder) { ?>
											<option value="<?= tohtml($share_folder) ?>"><?= tohtml($share_folder) ?></option>
										<?php } ?>
									</select>
									<select class="form-select" style="flex:1 1 150px;" name="v_fshare_new_account" aria-label="<?= tohtml( _("Account to share it with")) ?>">
										<option value=""><?= tohtml( _("with")) ?>&hellip;</option>
										<?php foreach ($v_share_accounts as $share_account) {
											if ($share_account == $v_account) continue;
										?>
											<option value="<?= tohtml($share_account) ?>"><?= tohtml($share_account . "@" . $v_domain) ?></option>
										<?php } ?>
									</select>
									<select class="form-select" style="flex:0 1 190px;" name="v_fshare_new_level" aria-label="<?= tohtml( _("Access")) ?>">
										<option value="read"><?= tohtml( _("Read only")) ?></option>
										<option value="manage"><?= tohtml( _("Read and manage")) ?></option>
									</select>
								</div>
							<?php } ?>
						</div>
					<?php } ?>
				</div>
				<div class="sidebar-right-grid-sidebar">
					<?php require $_SERVER["HESTIA"] . "/web/templates/includes/email-settings-panel.php"; ?>
				</div>
			</div>
		</div>

	</form>

</div>
