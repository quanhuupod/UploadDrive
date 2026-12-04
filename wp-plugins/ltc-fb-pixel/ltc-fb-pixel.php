<?php
/**
 * Plugin Name: LTC Facebook Pixel
 * Description: Gắn Facebook Pixel cho WooCommerce, gọn nhẹ: pixel tải sau khi trang hiện xong; đo Xem sản phẩm, Tải ảnh xem thử, Thêm vào giỏ, Thanh toán, Mua hàng. Conversions API (gửi từ máy chủ) tuỳ chọn. Cài đặt: WooCommerce → Facebook Pixel.
 * Version: 1.0.0
 * Author: Live The Cup
 * Requires Plugins: woocommerce
 * Text Domain: ltc-fb-pixel
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

define( 'LTC_FBP_OPT', 'ltc_fbp' );

/* ===================== Cài đặt ===================== */

function ltc_fbp_opt( $k = null ) {
	$o = wp_parse_args(
		(array) get_option( LTC_FBP_OPT, array() ),
		array( 'pixel_id' => '', 'token' => '', 'test_code' => '', 'skip_staff' => 1 )
	);
	return null === $k ? $o : $o[ $k ];
}

/* Có chạy pixel cho lượt xem này không (bỏ qua admin/nhân viên shop để số liệu sạch). */
function ltc_fbp_on() {
	if ( '' === ltc_fbp_opt( 'pixel_id' ) || ( is_admin() && ! wp_doing_ajax() ) ) {
		return false;
	}
	if ( ltc_fbp_opt( 'skip_staff' ) && current_user_can( 'edit_shop_orders' ) ) {
		return false;
	}
	return true;
}

add_action( 'admin_menu', function () {
	add_submenu_page( 'woocommerce', 'Facebook Pixel', 'Facebook Pixel', 'manage_woocommerce', 'ltc-fbp', 'ltc_fbp_page' );
}, 60 );

add_filter( 'plugin_action_links_' . plugin_basename( __FILE__ ), function ( $l ) {
	array_unshift( $l, '<a href="' . esc_url( admin_url( 'admin.php?page=ltc-fbp' ) ) . '">Cài đặt</a>' );
	return $l;
} );

add_action( 'admin_post_ltc_fbp_save', function () {
	if ( ! current_user_can( 'manage_woocommerce' ) ) {
		wp_die( 'Không có quyền.' );
	}
	check_admin_referer( 'ltc_fbp_save' );
	$old = ltc_fbp_opt();
	$new = array(
		'pixel_id'   => preg_replace( '/\D/', '', wp_unslash( $_POST['pixel_id'] ?? '' ) ),
		'test_code'  => sanitize_text_field( wp_unslash( $_POST['test_code'] ?? '' ) ),
		'skip_staff' => empty( $_POST['skip_staff'] ) ? 0 : 1,
		'token'      => $old['token'],
	);
	$tok = trim( (string) wp_unslash( $_POST['token'] ?? '' ) );
	if ( '' !== $tok ) {
		$new['token'] = preg_replace( '/[^A-Za-z0-9_\-]/', '', $tok );
	}
	if ( ! empty( $_POST['token_clear'] ) ) {
		$new['token'] = '';
	}
	update_option( LTC_FBP_OPT, $new, false );
	wp_safe_redirect( admin_url( 'admin.php?page=ltc-fbp&saved=1' ) );
	exit;
} );

function ltc_fbp_page() {
	$o    = ltc_fbp_opt();
	$last = get_transient( 'ltc_fbp_last' );
	?>
	<div class="wrap">
		<h1>Facebook Pixel</h1>
		<?php if ( isset( $_GET['saved'] ) ) : ?><div class="notice notice-success is-dismissible"><p>Đã lưu.</p></div><?php endif; ?>
		<form method="post" action="<?php echo esc_url( admin_url( 'admin-post.php' ) ); ?>">
			<input type="hidden" name="action" value="ltc_fbp_save">
			<?php wp_nonce_field( 'ltc_fbp_save' ); ?>
			<table class="form-table" role="presentation">
				<tr><th><label for="ltc-pid">Pixel ID</label></th>
					<td><input id="ltc-pid" name="pixel_id" class="regular-text" inputmode="numeric" value="<?php echo esc_attr( $o['pixel_id'] ); ?>" placeholder="VD: 123456789012345">
					<p class="description">Dãy số trong Events Manager → Nguồn dữ liệu. Để trống = tắt pixel.</p></td></tr>
				<tr><th><label for="ltc-tok">Conversions API token</label></th>
					<td><input id="ltc-tok" name="token" type="password" class="regular-text" autocomplete="off" value="" placeholder="<?php echo $o['token'] ? 'Đã lưu, để trống nếu không đổi' : 'Không bắt buộc'; ?>">
					<?php if ( $o['token'] ) : ?><label style="margin-left:8px"><input type="checkbox" name="token_clear" value="1"> Xoá token</label><?php endif; ?>
					<p class="description">Tuỳ chọn. Có token thì Thêm vào giỏ, Thanh toán, Mua hàng được gửi thêm từ máy chủ (bù phần bị iOS/trình duyệt chặn). Lấy ở Events Manager → Cài đặt → Conversions API → Tạo mã truy cập.</p></td></tr>
				<tr><th><label for="ltc-tc">Mã sự kiện thử</label></th>
					<td><input id="ltc-tc" name="test_code" class="regular-text" value="<?php echo esc_attr( $o['test_code'] ); ?>" placeholder="VD: TEST12345">
					<p class="description">Chỉ điền khi đang kiểm tra ở tab "Kiểm tra sự kiện" của Events Manager. Nhớ xoá sau khi kiểm tra xong.</p></td></tr>
				<tr><th>Bỏ qua nhân viên</th>
					<td><label><input type="checkbox" name="skip_staff" value="1" <?php checked( $o['skip_staff'] ); ?>> Không đo khi admin / quản lý shop đang đăng nhập</label></td></tr>
			</table>
			<?php submit_button( 'Lưu' ); ?>
		</form>
		<h2>Sự kiện đang đo</h2>
		<ul style="list-style:disc;padding-left:20px">
			<li><b>PageView</b> – mọi trang</li>
			<li><b>ViewContent</b> – xem trang sản phẩm</li>
			<li><b>TaiAnhXemThu</b> (tuỳ chỉnh) – khách tải ảnh lên để xem thử</li>
			<li><b>AddToCart</b> – thêm vào giỏ (kèm giá, size)</li>
			<li><b>InitiateCheckout</b> – vào trang thanh toán</li>
			<li><b>Purchase</b> – đặt hàng xong (mỗi đơn chỉ đo 1 lần)</li>
		</ul>
		<p class="description">Không gửi ảnh hay nội dung cá nhân hoá của khách. Email/số điện thoại chỉ gửi dạng mã hoá SHA-256 để Facebook khớp đơn.</p>
		<?php if ( $last ) : ?>
			<h2>Lần gửi Conversions API gần nhất (khi bật mã thử)</h2>
			<pre style="background:#fff;padding:10px;max-width:800px;white-space:pre-wrap"><?php echo esc_html( $last ); ?></pre>
		<?php endif; ?>
	</div>
	<?php
}

register_uninstall_hook( __FILE__, 'ltc_fbp_uninstall' );
function ltc_fbp_uninstall() {
	delete_option( LTC_FBP_OPT );
	delete_transient( 'ltc_fbp_last' );
}

/* ===================== Dữ liệu ===================== */

function ltc_fbp_hash( $v ) {
	$v = strtolower( trim( (string) $v ) );
	return '' === $v ? '' : hash( 'sha256', $v );
}

/* SĐT Việt Nam → dạng quốc tế chỉ gồm số (0912… → 84912…). */
function ltc_fbp_phone( $p ) {
	$p = preg_replace( '/\D/', '', (string) $p );
	if ( '' === $p ) {
		return '';
	}
	if ( 0 === strpos( $p, '0' ) ) {
		$p = '84' . substr( $p, 1 );
	}
	return $p;
}

/* Thông tin khớp người dùng (đã mã hoá) từ đơn hàng hoặc tài khoản đang đăng nhập. */
function ltc_fbp_user( $order = null ) {
	$em = $ph = $fn = $ct = '';
	if ( $order instanceof WC_Order ) {
		$em = $order->get_billing_email();
		$ph = ltc_fbp_phone( $order->get_billing_phone() );
		$fn = $order->get_billing_first_name();
		$ct = $order->get_billing_city();
	} elseif ( is_user_logged_in() ) {
		$u  = wp_get_current_user();
		$em = $u->user_email;
		$ph = ltc_fbp_phone( get_user_meta( $u->ID, 'billing_phone', true ) );
	}
	return array_filter( array(
		'em'      => ltc_fbp_hash( $em ),
		'ph'      => ltc_fbp_hash( $ph ),
		'fn'      => ltc_fbp_hash( $fn ),
		'ct'      => ltc_fbp_hash( preg_replace( '/\s+/', '', remove_accents( (string) $ct ) ) ),
		'country' => ltc_fbp_hash( 'vn' ),
	) );
}

function ltc_fbp_item_id( $product ) {
	return (string) $product->get_id();
}

function ltc_fbp_cart_data() {
	$ids = $contents = array();
	$n   = 0;
	if ( function_exists( 'WC' ) && WC()->cart ) {
		foreach ( WC()->cart->get_cart() as $it ) {
			$id         = (string) ( $it['variation_id'] ? $it['variation_id'] : $it['product_id'] );
			$ids[]      = $id;
			$contents[] = array( 'id' => $id, 'quantity' => (int) $it['quantity'] );
			$n         += (int) $it['quantity'];
		}
	}
	return array(
		'content_ids'  => $ids,
		'contents'     => $contents,
		'content_type' => 'product',
		'num_items'    => $n,
		'value'        => function_exists( 'WC' ) && WC()->cart ? (float) WC()->cart->get_total( 'edit' ) : 0,
		'currency'     => get_woocommerce_currency(),
	);
}

/* ===================== Hàng đợi sự kiện ===================== */

$GLOBALS['ltc_fbp_q'] = array();

/* Ghi nhận 1 sự kiện: in ra trình duyệt (pixel) + gửi máy chủ (CAPI) cùng event_id để Facebook gộp, không đếm trùng. */
function ltc_fbp_track( $name, $data, $order = null, $url = '', $later = false ) {
	$ev = array( 'n' => $name, 'd' => $data, 'id' => wp_generate_uuid4() );
	if ( $later && function_exists( 'WC' ) && WC()->session ) {
		$q   = (array) WC()->session->get( 'ltc_fbp_q', array() );
		$q[] = $ev;
		WC()->session->set( 'ltc_fbp_q', array_slice( $q, -10 ) );
	} else {
		$GLOBALS['ltc_fbp_q'][] = $ev;
	}
	ltc_fbp_capi( $ev, $order, $url );
}

function ltc_fbp_capi( $ev, $order = null, $url = '' ) {
	$o = ltc_fbp_opt();
	if ( '' === $o['token'] || '' === $o['pixel_id'] ) {
		return;
	}
	$user = ltc_fbp_user( $order );
	foreach ( $user as $k => $v ) {
		$user[ $k ] = array( $v );
	}
	$ip = class_exists( 'WC_Geolocation' ) ? WC_Geolocation::get_ip_address() : ( $_SERVER['REMOTE_ADDR'] ?? '' );
	if ( $ip ) {
		$user['client_ip_address'] = $ip;
	}
	if ( ! empty( $_SERVER['HTTP_USER_AGENT'] ) ) {
		$user['client_user_agent'] = substr( sanitize_text_field( wp_unslash( $_SERVER['HTTP_USER_AGENT'] ) ), 0, 400 );
	}
	foreach ( array( '_fbp' => 'fbp', '_fbc' => 'fbc' ) as $c => $k ) {
		if ( ! empty( $_COOKIE[ $c ] ) ) {
			$user[ $k ] = sanitize_text_field( wp_unslash( $_COOKIE[ $c ] ) );
		}
	}
	$body = array(
		'data'         => wp_json_encode( array( array(
			'event_name'       => $ev['n'],
			'event_time'       => time(),
			'event_id'         => $ev['id'],
			'action_source'    => 'website',
			'event_source_url' => $url ? $url : home_url( add_query_arg( array() ) ),
			'user_data'        => $user,
			'custom_data'      => $ev['d'],
		) ) ),
		'access_token' => $o['token'],
	);
	$test = '' !== $o['test_code'];
	if ( $test ) {
		$body['test_event_code'] = $o['test_code'];
	}
	$r = wp_remote_post( 'https://graph.facebook.com/' . rawurlencode( $o['pixel_id'] ) . '/events', array(
		'body'     => $body,
		'timeout'  => $test ? 8 : 3,
		'blocking' => $test,
	) );
	if ( $test ) {
		$msg = is_wp_error( $r ) ? 'Lỗi: ' . $r->get_error_message() : wp_remote_retrieve_response_code( $r ) . ' ' . wp_remote_retrieve_body( $r );
		set_transient( 'ltc_fbp_last', gmdate( 'Y-m-d H:i' ) . ' UTC · ' . $ev['n'] . ' → ' . substr( $msg, 0, 600 ), DAY_IN_SECONDS );
	}
}

/* Thêm vào giỏ: trang thường chuyển hướng sau khi thêm, nên lưu lại để in ở trang kế tiếp. */
add_action( 'woocommerce_add_to_cart', function ( $key, $pid, $qty, $vid ) {
	if ( ! ltc_fbp_on() ) {
		return;
	}
	$p = wc_get_product( $vid ? $vid : $pid );
	if ( ! $p ) {
		return;
	}
	$id = ltc_fbp_item_id( $p );
	ltc_fbp_track( 'AddToCart', array(
		'content_ids'  => array( $id ),
		'contents'     => array( array( 'id' => $id, 'quantity' => (int) $qty ) ),
		'content_name' => $p->get_name(),
		'content_type' => 'product',
		'value'        => (float) wc_get_price_to_display( $p ) * (int) $qty,
		'currency'     => get_woocommerce_currency(),
	), null, $p->get_permalink(), true );
}, 20, 4 );

/* Vào trang thanh toán. */
add_action( 'template_redirect', function () {
	if ( ! ltc_fbp_on() || ! function_exists( 'is_checkout' ) || ! is_checkout() || is_wc_endpoint_url() || 'GET' !== ( $_SERVER['REQUEST_METHOD'] ?? '' ) ) {
		return;
	}
	if ( WC()->cart && ! WC()->cart->is_empty() ) {
		ltc_fbp_track( 'InitiateCheckout', ltc_fbp_cart_data(), null, wc_get_checkout_url() );
	}
} );

/* Đặt hàng xong: mỗi đơn chỉ đo 1 lần (tải lại trang cảm ơn không đếm thêm). */
add_action( 'woocommerce_thankyou', function ( $order_id ) {
	if ( ! ltc_fbp_on() ) {
		return;
	}
	$order = wc_get_order( $order_id );
	if ( ! $order || $order->get_meta( '_ltc_fbp_done' ) ) {
		return;
	}
	$ids = $contents = array();
	$n   = 0;
	foreach ( $order->get_items() as $it ) {
		$id         = (string) ( $it->get_variation_id() ? $it->get_variation_id() : $it->get_product_id() );
		$ids[]      = $id;
		$contents[] = array( 'id' => $id, 'quantity' => (int) $it->get_quantity(), 'item_price' => (float) $order->get_item_subtotal( $it, true ) );
		$n         += (int) $it->get_quantity();
	}
	ltc_fbp_track( 'Purchase', array(
		'content_ids'  => $ids,
		'contents'     => $contents,
		'content_type' => 'product',
		'num_items'    => $n,
		'value'        => (float) $order->get_total(),
		'currency'     => $order->get_currency(),
		'order_id'     => (string) $order->get_order_number(),
	), $order, $order->get_checkout_order_received_url() );
	$order->update_meta_data( '_ltc_fbp_done', time() );
	$order->save_meta_data();
}, 5 );

/* ===================== In ra trang ===================== */

add_action( 'wp_head', function () {
	if ( ! ltc_fbp_on() ) {
		return;
	}
	$am = ltc_fbp_user();
	if ( function_exists( 'is_order_received_page' ) && is_order_received_page() ) {
		$oid = absint( get_query_var( 'order-received' ) );
		$ord = $oid ? wc_get_order( $oid ) : null;
		$key = isset( $_GET['key'] ) ? wc_clean( wp_unslash( $_GET['key'] ) ) : '';
		if ( $ord && $key && hash_equals( $ord->get_order_key(), $key ) ) {
			$am = ltc_fbp_user( $ord );
		}
	}
	unset( $am['country'] );
	?>
<script>
!function(f){if(f.fbq)return;var n=f.fbq=function(){n.callMethod?n.callMethod.apply(n,arguments):n.queue.push(arguments)};if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';n.queue=[]}(window);
fbq('init',<?php echo wp_json_encode( ltc_fbp_opt( 'pixel_id' ) ); ?>,<?php echo wp_json_encode( (object) $am ); ?>);
fbq('track','PageView');
(function(){function go(){var s=document.createElement('script');s.async=true;s.src='https://connect.facebook.net/en_US/fbevents.js';document.head.appendChild(s);}
if(document.readyState==='complete'){setTimeout(go,0);}else{window.addEventListener('load',function(){setTimeout(go,0);});}})();
</script>
	<?php
}, 2 );

add_action( 'wp_footer', function () {
	if ( ! ltc_fbp_on() ) {
		return;
	}
	$q = $GLOBALS['ltc_fbp_q'];
	if ( function_exists( 'WC' ) && WC()->session ) {
		$s = (array) WC()->session->get( 'ltc_fbp_q', array() );
		if ( $s ) {
			$q = array_merge( $s, $q );
			WC()->session->set( 'ltc_fbp_q', array() );
		}
	}
	$view = null;
	if ( function_exists( 'is_product' ) && is_product() ) {
		$p = wc_get_product( get_queried_object_id() );
		if ( $p ) {
			$view = array(
				'content_ids'  => array( ltc_fbp_item_id( $p ) ),
				'content_name' => $p->get_name(),
				'content_type' => 'product',
				'value'        => (float) wc_get_price_to_display( $p ),
				'currency'     => get_woocommerce_currency(),
			);
		}
	}
	?>
<script>
(function(){if(!window.fbq){return;}
function rid(){return 'v'+Date.now().toString(36)+Math.random().toString(36).slice(2,10);}
var q=<?php echo wp_json_encode( array_values( $q ) ); ?>,v=<?php echo wp_json_encode( $view ); ?>;
q.forEach(function(e){fbq('track',e.n,e.d,{eventID:e.id});});
if(v){fbq('track','ViewContent',v,{eventID:rid()});
var sent=false;document.addEventListener('change',function(e){var t=e.target;if(sent||!t||!t.matches||!t.matches('.apv-box input[type=file]')){return;}if(!t.files||!t.files.length){return;}sent=true;fbq('trackCustom','TaiAnhXemThu',{content_ids:v.content_ids,content_name:v.content_name},{eventID:rid()});},true);}
})();
</script>
	<?php
}, 99 );
