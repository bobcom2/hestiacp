<div class="login">
	<a href="/" class="u-block u-mb40">
		<img src="/images/logo.svg" alt="<?= tohtml($_SESSION["APP_NAME"]) ?>" width="100" height="120">
	</a>
	<form id="login-form" method="post" action="/login/">
		<input type="hidden" name="token" value="<?= tohtml($_SESSION["token"]) ?>">
		<h1 class="login-title">
			<?= tohtml( _("Two-factor Authentication")) ?>
		</h1>
		<?php if (!empty($error)) { ?>
			<p class="error"><?= tohtml($error) ?></p>
		<?php } ?>
		<?php
		$twofa_ways = function_exists("hcp_twofa_methods") ? hcp_twofa_methods($_SESSION["login"]["username"]) : ["email" => false, "app" => true];
		if (!empty($twofa_ways["error"])) {
			$twofa_ways = ["email" => false, "app" => true];
		}
		$twofa_note = $_SESSION["twofa_email_note"] ?? "";
		unset($_SESSION["twofa_email_note"]);
		?>
		<?php if ($twofa_note !== "") { ?>
			<p class="u-mb10"><?= tohtml($twofa_note) ?></p>
		<?php } ?>
		<?php if ($twofa_ways["email"] !== false && !$twofa_ways["app"]) { ?>
			<p class="u-mb10"><?= tohtml(sprintf(_("Enter the login code sent to %s. Codes are valid for 10 minutes."), $twofa_ways["email"])) ?></p>
		<?php } elseif ($twofa_ways["email"] !== false) { ?>
			<p class="u-mb10"><?= tohtml(sprintf(_("Enter the code from your authenticator app, or have a code sent to %s."), $twofa_ways["email"])) ?></p>
		<?php } ?>
		<div class="u-mb20">
			<label for="twofa" class="form-label u-side-by-side">
				<?= tohtml($twofa_ways["email"] !== false && !$twofa_ways["app"] ? _("Code") : _("2FA Token")) ?>
				<?php if ($twofa_ways["app"]) { ?>
				<a class="login-form-link" href="/reset2fa/">
					<?= tohtml( _("Forgot Token")) ?>
				</a>
				<?php } ?>
			</label>
			<input type="text" class="form-control" name="twofa" id="twofa" autocomplete="one-time-code" required autofocus>
		</div>
		<div class="u-side-by-side">
			<button type="submit" class="button">
				<i class="fas fa-right-to-bracket"></i><?= tohtml( _("Login")) ?>
			</button>
			<a href="/login/?logout" class="button button-secondary">
				<?= tohtml( _("Back")) ?>
			</a>
		</div>
	</form>
	<?php if ($twofa_ways["email"] !== false) { ?>
		<form method="post" action="/login/" class="u-mt20">
			<input type="hidden" name="token" value="<?= tohtml($_SESSION["token"]) ?>">
			<input type="hidden" name="twofa_email" value="1">
			<button type="submit" class="button button-secondary">
				<i class="fas fa-envelope"></i><?= tohtml($twofa_ways["app"] ? _("Email me a code") : _("Send a new code")) ?>
			</button>
		</form>
	<?php } ?>
</div>
