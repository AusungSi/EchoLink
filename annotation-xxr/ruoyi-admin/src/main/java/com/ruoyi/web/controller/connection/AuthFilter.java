/*
 * Create with Intellij IDEA.
 * @Project Name: annotation-xxr
 * @JDK Version :
 * @Author      : 162010125 张书康
 * @Owner       : fusheng
 * @Data        : 2023/12/17
 * @Time        : 16:17
 * @Description :
 */
package com.ruoyi.web.controller.connection;

import com.ruoyi.common.annotation.Anonymous;
import com.ruoyi.common.core.controller.BaseController;
import io.swagger.annotations.Api;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.*;
import org.springframework.http.converter.ByteArrayHttpMessageConverter;
import org.springframework.web.bind.annotation.*;
import org.springframework.web.client.RestTemplate;

import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.util.*;

@Api
@RestController
@RequestMapping("/pythonApi")
@CrossOrigin(origins = "*", methods = {RequestMethod.GET, RequestMethod.POST}, allowedHeaders = "*")
public class AuthFilter extends BaseController {
    @Value("${ruoyi.python-server}")
    String pythonServer;

    private final RestTemplate restTemplate;


    public AuthFilter() {
        restTemplate = new RestTemplate();
        restTemplate.setMessageConverters(Collections.singletonList(new ByteArrayHttpMessageConverter()));

    }



    private HttpHeaders extractRequestHeaders(HttpServletRequest request) {
        // 复制请求头
        HttpHeaders headers = new HttpHeaders();
        Enumeration<String> headerNames = request.getHeaderNames();
        while (headerNames.hasMoreElements()) {
            String headerName = headerNames.nextElement();
            Enumeration<String> headerValues = request.getHeaders(headerName);
            while (headerValues.hasMoreElements()) {
                String headerValue = headerValues.nextElement();
                headers.add(headerName, headerValue);
            }
        }
        return headers;
    }

    private byte[] getRequestBody(HttpServletRequest request) {
        try (InputStream inputStream = request.getInputStream();
             ByteArrayOutputStream outputStream = new ByteArrayOutputStream()) {
            byte[] buffer = new byte[4096];
            int bytesRead;
            while ((bytesRead = inputStream.read(buffer)) != -1) {
                outputStream.write(buffer, 0, bytesRead);
            }
            return outputStream.toByteArray();
        } catch (IOException e) {
            throw new RuntimeException("读取请求体失败");
        }
    }

    //    @PreAuthorize("@ss.hasPermi('python')")
//    @PermissionCheck
    @Anonymous
    @RequestMapping("**")
    public Object doFilter(
            HttpServletRequest request,
            HttpServletResponse response,
            @RequestBody(required = false) byte[] body) {
        String url = pythonServer + request.getRequestURI().replaceFirst("/pythonApi/", "/");
//        byte[] body = getRequestBody(request);
        HttpMethod method = HttpMethod.valueOf(request.getMethod());
        HttpHeaders headers = extractRequestHeaders(request);
//        System.err.println(body.length);
        String queryString = request.getQueryString();
        if (queryString != null) {
            url += "?" + queryString;
        }
        HttpEntity<byte[]> requestEntity = new HttpEntity<>(body, headers);
        try {
            return restTemplate.exchange(url, method, requestEntity, byte[].class);
        }
        catch (Exception exception) {
            return error("请求异常" + exception.getMessage());
        }
    }


}
