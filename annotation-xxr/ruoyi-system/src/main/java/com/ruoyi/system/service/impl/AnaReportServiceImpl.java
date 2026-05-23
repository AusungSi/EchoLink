package com.ruoyi.system.service.impl;

import java.util.List;
import com.ruoyi.common.utils.DateUtils;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.stereotype.Service;
import com.ruoyi.system.mapper.AnaReportMapper;
import com.ruoyi.system.domain.AnaReport;
import com.ruoyi.system.service.IAnaReportService;

/**
 * 诊断报告，字段待定Service业务层处理
 * 
 * @author 于泽星
 * @date 2023-07-08
 */
@Service
public class AnaReportServiceImpl implements IAnaReportService 
{
    @Autowired
    private AnaReportMapper anaReportMapper;

    /**
     * 查询诊断报告，字段待定
     * 
     * @param id 诊断报告，字段待定主键
     * @return 诊断报告，字段待定
     */
    @Override
    public AnaReport selectAnaReportById(Long id)
    {
        return anaReportMapper.selectAnaReportById(id);
    }

    /**
     * 查询诊断报告，字段待定列表
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 诊断报告，字段待定
     */
    @Override
    public List<AnaReport> selectAnaReportList(AnaReport anaReport)
    {
        return anaReportMapper.selectAnaReportList(anaReport);
    }

    /**
     * 新增诊断报告，字段待定
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 结果
     */
    @Override
    public int insertAnaReport(AnaReport anaReport)
    {
        anaReport.setCreateTime(DateUtils.getNowDate());
        return anaReportMapper.insertAnaReport(anaReport);
    }

    /**
     * 修改诊断报告，字段待定
     * 
     * @param anaReport 诊断报告，字段待定
     * @return 结果
     */
    @Override
    public int updateAnaReport(AnaReport anaReport)
    {
        anaReport.setUpdateTime(DateUtils.getNowDate());
        return anaReportMapper.updateAnaReport(anaReport);
    }

    /**
     * 批量删除诊断报告，字段待定
     * 
     * @param ids 需要删除的诊断报告，字段待定主键
     * @return 结果
     */
    @Override
    public int deleteAnaReportByIds(Long[] ids)
    {
        return anaReportMapper.deleteAnaReportByIds(ids);
    }

    /**
     * 删除诊断报告，字段待定信息
     * 
     * @param id 诊断报告，字段待定主键
     * @return 结果
     */
    @Override
    public int deleteAnaReportById(Long id)
    {
        return anaReportMapper.deleteAnaReportById(id);
    }
}
